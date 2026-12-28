"""
Portfolio Agent orchestration layer for AI Portfolio Analytics Agent.
Routes natural-language questions to the appropriate analytical tool
(SQLQueryTool or ExposureCalculator) and returns structured responses.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Union

from . import routing
from .conversation import (
    CAPABILITY_DETAILS,
    CAPABILITY_MODE_GEMINI,
    CAPABILITY_MODE_RULES,
    CONVERSATION_EXAMPLE_QUESTIONS,
    CONVERSATION_MESSAGES,
    OUT_OF_SCOPE_MESSAGE,
)
from .database import PortfolioDatabase
from .answer_verifier import AnswerVerifier
from .financial_verifier import FinancialVerifier, apply_verification, unavailable_verification
from .hybrid_tool import HybridAnalysisTool, TOOL_NAME as HYBRID_TOOL, is_hybrid_question
from .scenario_tool import TOOL_NAME as SCENARIO_TOOL, ScenarioTool, is_scenario_question, parse_scenario_request
from .scenario_verifier import ScenarioVerifier
from .intent_classifier import (
    Intent,
    IntentClassifierConfig,
    IntentClassifierUnavailable,
    LocalIntentClassifier,
    build_default_classifier,
)
from .tools import SQLQueryTool, ExposureCalculator

logger = logging.getLogger(__name__)

_UNSET: Any = object()  # sentinel: "read the intent-classifier setting from the environment"


class PortfolioAgent:
    """
    Orchestration layer for the AI Portfolio Analytics Agent.

    Responsibilities:
    1. Accept natural-language questions.
    2. Validate user input.
    3. Detect sector-exposure intent.
    4. Extract or resolve portfolio identifiers/names.
    5. Route exposure questions to ExposureCalculator.
    6. Route general portfolio questions to SQLQueryTool.
    7. Return a consistent structured response.
    8. Handle tool failures gracefully.
    9. Handle unsupported questions.
    10. Preserve tool execution metadata.
    """

    def __init__(
        self,
        db: Optional[PortfolioDatabase] = None,
        sql_tool: Optional[SQLQueryTool] = None,
        exposure_tool: Optional[ExposureCalculator] = None,
        intent_classifier: Any = _UNSET,
        financial_verifier: Any = _UNSET,
        answer_verifier: Any = _UNSET,
        scenario_verifier: Any = _UNSET,
    ) -> None:
        """
        ``intent_classifier``: a LocalIntentClassifier to use, ``None`` to disable semantic intent
        classification (legacy routing), or omitted to follow the environment
        (PORTFOLIO_INTENT_CLASSIFIER=on|off; on by default). Nothing is loaded until first use.
        """
        self.db = db or PortfolioDatabase()
        self.sql_tool = sql_tool or SQLQueryTool(db=self.db)
        self.exposure_tool = exposure_tool or ExposureCalculator(db=self.db)
        # Independent recomputation of every exposure result (portfolio_agent/financial_verifier.py). None means no
        # verifier is available: exposure figures are then withheld (status 'unverified'), never shown unchecked.
        self.financial_verifier: Optional[FinancialVerifier] = (
            FinancialVerifier(self.db) if financial_verifier is _UNSET else financial_verifier
        )
        # Final-response verification (portfolio_agent/answer_verifier.py): consistency of the response with its
        # structured tool evidence. None disables it (debugging / tests that use fake tool results).
        self.answer_verifier: Optional[AnswerVerifier] = AnswerVerifier() if answer_verifier is _UNSET else answer_verifier
        # Independent verification of scenario / stress-test results (portfolio_agent/scenario_verifier.py). None means
        # no verifier is available: scenario figures are then withheld (status 'unverified'), never shown unchecked.
        self.scenario_verifier: Optional[ScenarioVerifier] = ScenarioVerifier(self.db) if scenario_verifier is _UNSET else scenario_verifier
        self.intent_classifier: Optional[LocalIntentClassifier] = (
            build_default_classifier() if intent_classifier is _UNSET else intent_classifier
        )
        self._classifier_warned = False

    def prepare_intent_classifier(self) -> Optional[str]:
        """
        Load the intent model now (so the first question is fast) and return a human-readable problem
        description, or None when it is ready or intentionally disabled. Never raises.
        """
        if self.intent_classifier is None:
            return None
        try:
            self.intent_classifier.warm_up()
            return None
        except IntentClassifierUnavailable as exc:
            return str(exc)

    def answer_question(self, question: str) -> Dict[str, Any]:
        """
        Process a question and return the structured response, with analytical results checked by the AnswerVerifier
        (``result['answer_verification']``; inconsistent data is withheld). See ``_answer_question_unverified``.
        """
        response = self._answer_question_unverified(question)
        return response if self.answer_verifier is None else self.answer_verifier.verify_response(response)

    def _answer_question_unverified(self, question: str) -> Dict[str, Any]:
        """
        Process a natural-language question and return a structured response.

        Parameters:
            question: The user's natural-language question.

        Returns:
            A JSON-compatible dictionary:
            {
                "status": "success" | "unsupported" | "error" | "no_equity_holdings" | "conversation" | "partial",
                "question": str,
                "selected_tool": "sql_query" | "exposure_calculator" | "hybrid_analysis" | "scenario_analysis" | None,
                "route_reason": str,
                "result": Dict[str, Any] | None,
                "error": Optional[str]
            }
        """
        # --- Input validation ---
        if not question or not isinstance(question, str) or not question.strip():
            return self._make_response(
                status="error",
                question=question if isinstance(question, str) else str(question),
                selected_tool=None,
                route_reason="Input validation failed.",
                result=None,
                error="Question cannot be empty or whitespace.",
            )

        question = question.strip()

        # --- Conversational intents: answered directly, no tool or LLM is invoked ---
        intent = self._detect_conversation_intent(question)
        if intent is not None:
            return self._handle_conversation(question, intent)

        # --- Local semantic intent classification (no Gemini, no network) ---
        if self.intent_classifier is None:
            return self._route_analytical(question)  # classifier disabled: legacy routing, unchanged
        try:
            verdict = self.intent_classifier.classify(question)
        except IntentClassifierUnavailable as exc:
            # Fail safe: answer with the deterministic path only. Gemini is never used just because
            # classification was impossible (it could be spent on greetings or off-topic text).
            if not self._classifier_warned:
                self._classifier_warned = True
                logger.warning("Intent classifier unavailable; using deterministic routing only. %s", exc)
            return self._route_analytical(
                question,
                allow_gemini=False,
                gemini_skip_reason="Gemini skipped: the local intent classifier is unavailable (see setup instructions).",
            )
        logger.debug("Intent %s (%s) for %r", verdict.intent.value, verdict.reason, question)

        # Precedence: a historical / descriptive question about a portfolio's stored performance or risk data goes to the SQL
        # path whatever the classifier leaned towards (sector exposure, unsupported, unclear). Conversational verdicts are kept.
        if (not verdict.is_conversational and verdict.intent != Intent.PORTFOLIO_ANALYTICS and self._is_historical_risk_question(question)
                and not self._is_exposure_question(question) and self._mentions_portfolio(question)):
            return self._route_analytical(question, hint=Intent.PORTFOLIO_ANALYTICS, allow_gemini=True)
        if verdict.is_conversational:
            return self._handle_conversation(question, verdict.intent.value.lower(), local_semantic=True)
        if verdict.is_analytical:
            # Original question, unchanged: analytical routing and Gemini/rule-based SQL are exactly as before.
            return self._route_analytical(question, hint=verdict.intent)
        if verdict.intent == Intent.UNSUPPORTED:
            return self._handle_out_of_scope(question)
        return self._handle_conversation(question, "clarification", local_semantic=True)  # UNKNOWN

    def _route_analytical(
        self,
        question: str,
        hint: Optional[Intent] = None,
        allow_gemini: bool = True,
        gemini_skip_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Existing tool routing. ``hint`` is the classifier's view and can only add, never remove, exposure routing."""
        # Hypothetical stress / what-if questions with a stated shock go to the deterministic scenario tool (no Gemini).
        # Historical and descriptive questions never match, so existing SQL / exposure / hybrid routing is unchanged.
        if is_scenario_question(question):
            return self._handle_scenario(question)
        # Hybrid: an exposure request AND a data request in one question. Plain SQL-only and exposure-only questions
        # never reach this branch, so their routing is unchanged.
        historical = self._is_historical_risk_question(question)
        exposure_signal = self._is_exposure_question(question) or (hint == Intent.SECTOR_EXPOSURE and not self._has_exposure_exclusion(question) and not historical)
        if exposure_signal and is_hybrid_question(question, True):
            return self._handle_hybrid(question, allow_gemini=allow_gemini, gemini_skip_reason=gemini_skip_reason)
        if self._is_exposure_question(question):
            return self._handle_exposure(question)
        if hint == Intent.SECTOR_EXPOSURE and not self._has_exposure_exclusion(question) and not historical:
            # The classifier alone must not send a question to the exposure calculator unless a portfolio can be
            # identified: otherwise a plain data question ("total number of technology funds") would end in a
            # "which portfolio?" error. Without a portfolio it is answered by the SQL tool like any other data question.
            if self._known_portfolio_name(question) or self._extract_portfolio_name(question):
                return self._handle_exposure(question, prefer_known_name=True)
        return self._handle_sql(question, allow_gemini=allow_gemini, gemini_skip_reason=gemini_skip_reason)

    @staticmethod
    def _is_historical_risk_question(question: str) -> bool:
        return routing.is_historical_risk_question(question)

    def _mentions_portfolio(self, question: str) -> bool:
        return bool(re.search(r"\b(?:portfolios?|funds?)\b", question, re.IGNORECASE)) or self._known_portfolio_name(question) is not None

    @staticmethod
    def _has_exposure_exclusion(question: str) -> bool:
        return routing.has_exposure_exclusion(question)

    @staticmethod
    def _detect_conversation_intent(question: str) -> Optional[str]:
        return routing.detect_conversation_intent(question)

    def _handle_conversation(self, question: str, intent: str, local_semantic: bool = False) -> Dict[str, Any]:
        """
        Friendly reply for greetings, thanks, goodbyes, identity, capability and clarification requests.
        Never touches SQLQueryTool, Gemini or ExposureCalculator.
        """
        if intent == "clarification":
            reason = "The message was too vague to act on (local semantic classifier); asked for clarification without invoking any tool."
        else:
            how = " (local semantic classifier)" if local_semantic else ""
            reason = f"Recognised a conversational {intent}{how}; answered directly without invoking any tool."
        result: Dict[str, Any] = {
            "tool": "conversation",
            "intent": intent,
            "message": CONVERSATION_MESSAGES[intent],
            "suggested_questions": [] if intent == "goodbye" else list(CONVERSATION_EXAMPLE_QUESTIONS),
        }
        if intent == "capabilities":
            mode = CAPABILITY_MODE_GEMINI if getattr(self.sql_tool, "use_gemini", False) is True else CAPABILITY_MODE_RULES
            result["details"] = [*CAPABILITY_DETAILS, mode]
        return self._make_response(
            status="conversation",
            question=question,
            selected_tool=None,
            route_reason=reason,
            result=result,
            error=None,
        )

    def _handle_out_of_scope(self, question: str) -> Dict[str, Any]:
        """Friendly local rejection of an unrelated question. No tool and no Gemini call."""
        return self._make_response(
            status="unsupported",
            question=question,
            selected_tool=None,
            route_reason="Recognised an out-of-scope question (local semantic classifier); declined without invoking any tool.",
            result=None,
            error=OUT_OF_SCOPE_MESSAGE,
        )

    def _known_portfolio_name(self, question: str) -> Optional[str]:
        """Longest portfolio name from the database that appears in the question (case-insensitive)."""
        try:
            rows = self.db.execute_read_only("SELECT portfolio_name FROM portfolios")["rows"]
            names = [r["portfolio_name"] for r in rows if isinstance(r.get("portfolio_name"), str)]
        except Exception:
            return None
        lowered = question.lower()
        matches = [n for n in names if n.lower() in lowered]
        return max(matches, key=len) if matches else None

    def _is_exposure_question(self, question: str) -> bool:
        return routing.is_exposure_question(question)

    def _extract_portfolio_name(self, question: str) -> Optional[str]:
        return routing.extract_portfolio_name(question)

    def _handle_exposure(self, question: str, prefer_known_name: bool = False) -> Dict[str, Any]:
        """
        Route a sector-exposure question to ExposureCalculator.

        ``prefer_known_name`` is used when the *classifier* (not the keyword rules) identified the
        intent: the phrasing may not follow the "exposure for <name>" patterns, so a portfolio name
        that exists in the database is looked for first.
        """
        portfolio_name = (self._known_portfolio_name(question) if prefer_known_name else None) or self._extract_portfolio_name(question)

        if not portfolio_name:
            return self._make_response(
                status="error",
                question=question,
                selected_tool="exposure_calculator",
                route_reason="Detected sector-exposure intent but could not extract a portfolio name.",
                result=None,
                error=(
                    "Could not determine which portfolio to analyse. "
                    "Please specify a portfolio name, e.g. "
                    "'Show sector exposure for Quantum Systems Fund'."
                ),
            )

        try:
            result = self.exposure_tool.calculate(portfolio_name)
            # Exposure figures are only ever shown after independent verification. Failed, unverified (e.g. a database
            # problem) and "no verifier configured" all withhold the figures; they differ in verification.status.
            verification = self.financial_verifier.verify(result) if self.financial_verifier is not None else unavailable_verification(result)
            result = apply_verification(result, verification)
            return self._make_response(
                status=result.get("status", "error"),
                question=question,
                selected_tool="exposure_calculator",
                route_reason=f"Question matched sector-exposure intent for portfolio '{portfolio_name}'.",
                result=result,
                error=result.get("error"),
            )
        except Exception as exc:
            logger.error("ExposureCalculator raised an exception: %s", exc)
            return self._make_response(
                status="error",
                question=question,
                selected_tool="exposure_calculator",
                route_reason=f"Detected sector-exposure intent for portfolio '{portfolio_name}'.",
                result=None,
                error=f"Exposure calculation failed: {exc}",
            )

    def _sector_names(self) -> List[str]:
        try:
            return [r["sector_name"] for r in self.db.execute_read_only("SELECT sector_name FROM sectors")["rows"]]
        except Exception:
            return []

    def _handle_scenario(self, question: str) -> Dict[str, Any]:
        """Hypothetical scenario / stress test (see scenario_tool.py). Deterministic; Gemini is never involved."""
        reason = "Question asks for a hypothetical scenario or stress test; routed to the deterministic scenario tool (no Gemini)."
        spec = parse_scenario_request(question, self._sector_names())
        if not spec:
            return self._make_response(
                status="error", question=question, selected_tool=SCENARIO_TOOL, route_reason=reason, result=None,
                error="Please state the scenario: a predefined one (broad market downturn, severe market stress, technology sell-off, "
                      "energy shock) or a shock, e.g. 'Stress test the Global Horizons Fund under a 20% market decline'.",
            )
        portfolio_text = self._known_portfolio_name(question) or routing.scenario_portfolio_text(question)
        if not portfolio_text:
            return self._make_response(
                status="error", question=question, selected_tool=SCENARIO_TOOL, route_reason=reason, result=None,
                error="Please name the portfolio to stress, e.g. 'What happens to the Quantum Systems Fund if Technology falls 25%?'.",
            )
        tool = ScenarioTool(self.db, self.exposure_tool, self.scenario_verifier)
        result = tool.run(portfolio_text, spec.get("scenario_id"), spec.get("market_shock_pct"), spec.get("sector_shocks"))
        return self._make_response(status=result.get("status", "error"), question=question, selected_tool=SCENARIO_TOOL,
                                   route_reason=reason, result=result, error=result.get("error"))

    def _handle_hybrid(self, question: str, allow_gemini: bool = True, gemini_skip_reason: Optional[str] = None) -> Dict[str, Any]:
        """Questions that need both the SQL tool and the verified exposure calculation (see hybrid_tool.py)."""
        portfolio_text = self._known_portfolio_name(question) or self._extract_portfolio_name(question)
        reason = "Question asks for both portfolio data and sector exposure; routed to hybrid analysis (SQL Query Tool + Exposure Calculator, exposure independently verified)."
        if not portfolio_text:
            return self._make_response(
                status="error",
                question=question,
                selected_tool=HYBRID_TOOL,
                route_reason=reason,
                result=None,
                error="Could not determine which portfolio to analyse. Please name one, e.g. 'Show the holdings and sector exposure for the Quantum Systems Fund'.",
            )
        tool = HybridAnalysisTool(self.sql_tool, self.exposure_tool, self.financial_verifier)
        result = tool.execute(question, portfolio_text, allow_gemini=allow_gemini, gemini_skip_reason=gemini_skip_reason)
        return self._make_response(
            status=result["status"],
            question=question,
            selected_tool=HYBRID_TOOL,
            route_reason=reason,
            result=result,
            error=result.get("error"),
        )

    def _handle_sql(
        self,
        question: str,
        allow_gemini: bool = True,
        gemini_skip_reason: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Route a general analytical question to SQLQueryTool."""
        try:
            if allow_gemini:
                result = self.sql_tool.execute(question)
            else:  # classifier unavailable: deterministic generator only
                result = self.sql_tool.execute(question, allow_gemini=False, gemini_skip_reason=gemini_skip_reason)
            return self._make_response(
                status=result.get("status", "error"),
                question=question,
                selected_tool="sql_query",
                route_reason="Question routed to SQL query tool for database analysis.",
                result=result,
                error=result.get("error"),
            )
        except Exception as exc:
            logger.error("SQLQueryTool raised an exception: %s", exc)
            return self._make_response(
                status="error",
                question=question,
                selected_tool="sql_query",
                route_reason="Question routed to SQL query tool for database analysis.",
                result=None,
                error=f"SQL query tool failed: {exc}",
            )

    @staticmethod
    def _make_response(
        status: str,
        question: str,
        selected_tool: Optional[str],
        route_reason: str,
        result: Optional[Dict[str, Any]],
        error: Optional[str],
    ) -> Dict[str, Any]:
        """Build a standardised agent response dictionary."""
        return {
            "status": status,
            "question": question,
            "selected_tool": selected_tool,
            "route_reason": route_reason,
            "result": result,
            "error": error,
        }
