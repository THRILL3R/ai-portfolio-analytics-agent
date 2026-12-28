"""
How a question is read before any tool runs: conversational messages, sector-exposure and historical-risk wording,
and the portfolio name in the text. Pure string rules: no database, model or tool is used here.
PortfolioAgent (agent.py) decides what to do with the answers.
"""

from __future__ import annotations

import re
from typing import List, Optional

# Keywords that signal a sector-exposure question
_EXPOSURE_KEYWORDS: List[str] = [
    "sector exposure",
    "exposure breakdown",
    "sector allocation",
    "sector distribution",
    "sector mix",
    "sector weight",
    "exposure for",
    "show exposure",
    "calculate exposure",
    "calculate the sector exposure",
    "sector exposures",
    "percentage is invested in",
    "percentage invested in",
]

# Phrases that should NOT be routed to exposure. These signal the Q7-style
# cross-portfolio market-value calculation (quantity * current_price), which is a
# different metric from weight-based equity sector exposure and belongs to the SQL tool.
_EXPOSURE_EXCLUSIONS: List[str] = [
    "for each portfolio",
    "each portfolio",
    "by portfolio",
    "per portfolio",
    "across portfolios",
    "across all portfolios",
    "total portfolio value",
    "market value",
    "tech_percentage",
]

# --- Conversational intents (handled before any tool routing) -------------------------
# Only a message that is *entirely* a greeting / acknowledgement / goodbye matches (after
# lower-casing and stripping punctuation). "hi, show me the top holdings" or "hello world"
# do not match, so they keep their normal routing and unsupported-question handling.
_GREETING_RE = re.compile(
    r"^(?:(?:hi+|hello+|hey+|hiya|howdy|greetings|good (?:morning|afternoon|evening))"
    r"(?: (?:there|team|everyone|all))?(?: how are you(?: doing)?(?: today)?)?"
    r"|how are you(?: doing)?(?: today)?)$"
)
_THANKS_RE = re.compile(
    r"^(?:(?:ok(?:ay)?|great|cool|nice|perfect|awesome|got it|understood|sounds good|alright)(?: (?:thanks|thank you))?"
    r"|(?:thanks|thank you|thx|ty|many thanks|cheers)(?: (?:a lot|so much|very much|a ton))?(?: (?:again|mate))?"
    r"|(?:great|perfect|awesome|cool|nice) (?:thanks|thank you))$"
)
_GOODBYE_RE = re.compile(r"^(?:bye+|goodbye|good ?night|see you(?: later| soon)?|take care)$")

# Historical / descriptive questions about STORED performance and risk data (portfolio_performance, risk_metrics). They are
# answered from the database by the SQL tool; a classifier hint towards "sector exposure" must not divert them.
_HISTORICAL_RISK_RE = re.compile(
    r"\b(?:max(?:imum)?\s+drawdowns?|drawdowns?|volatilit(?:y|ies)|sharpe|sortino|c?var|value[\s-]at[\s-]risk|tracking\s+error|information\s+ratio|"
    r"beta|correlation|returns?|performance|nav|historical(?:ly)?|history|year[\s-]to[\s-]date|ytd|since\s+inception|"
    r"(?:last|previous|prior|past)\s+(?:\d+\s+)?(?:years?|quarters?|months?|weeks?|days?)|in\s+(?:19|20)\d{2})\b",
    re.IGNORECASE,
)

# Words captured by the "for <name>" / "in <name>" patterns that are not portfolio names.
_GENERIC_NAMES = ("portfolios", "portfolio", "each portfolio", "all portfolios", "the portfolio")


def detect_conversation_intent(question: str) -> Optional[str]:
    """Return 'greeting', 'thanks' or 'goodbye' if the whole message is one, else None."""
    norm = re.sub(r"[^a-z0-9 ]+", " ", question.lower())
    norm = " ".join(norm.split())
    if not norm or len(norm) > 40:
        return None
    if _GREETING_RE.match(norm):
        return "greeting"
    if _THANKS_RE.match(norm):
        return "thanks"
    if _GOODBYE_RE.match(norm):
        return "goodbye"
    return None


def is_historical_risk_question(question: str) -> bool:
    """Wording about stored historical returns, performance, drawdown, volatility, VaR, Sharpe, tracking error or a past period."""
    return bool(_HISTORICAL_RISK_RE.search(question))


def has_exposure_exclusion(question: str) -> bool:
    norm = question.lower()
    return any(excl in norm for excl in _EXPOSURE_EXCLUSIONS)


def is_exposure_question(question: str) -> bool:
    """
    Determine whether the question is asking for sector exposure.

    Uses keyword matching against exposure-specific phrases,
    while excluding questions that reference per-portfolio
    percentage breakdowns handled by the SQL tool (Q7).
    """
    norm = question.lower()

    # Check exclusions first — Q7 talks about "percentage" and "each portfolio"
    if has_exposure_exclusion(question):
        return False

    # Check for exposure keywords
    for kw in _EXPOSURE_KEYWORDS:
        if kw in norm:
            return True

    return False


def extract_portfolio_name(question: str) -> Optional[str]:
    """
    Extract a portfolio identifier from a sector-exposure question.

    Strategy:
    1. Match 'for <name>' pattern after exposure keywords.
    2. Match 'for the <name>' pattern.
    3. Match quoted portfolio names.
    4. Match 'portfolio <id>' pattern.
    5. Fallback: extract the noun phrase following the last exposure keyword.
    """
    norm = question.strip()

    # 1. Quoted portfolio name: "Quantum Systems Fund" or 'Quantum Systems Fund'
    quoted_match = re.search(r"""["']([^"']+)["']""", norm)
    if quoted_match:
        return quoted_match.group(1).strip()

    # 2. Pattern: "portfolio <id>" (numeric) — check before generic "for <name>"
    pid_match = re.search(r"\bportfolio\s+(\d+)\b", norm, re.IGNORECASE)
    if pid_match:
        return pid_match.group(1)

    # 3. Pattern: "for the <name>" or "for <name>" — capture until end or punctuation
    for_match = re.search(
        r"\bfor\s+(?:the\s+)?(.+?)(?:\?|$)",
        norm,
        re.IGNORECASE,
    )
    if for_match:
        candidate = for_match.group(1).strip().rstrip("?. ")
        # Filter out generic phrases that aren't portfolio names
        if candidate and candidate.lower() not in _GENERIC_NAMES:
            return candidate

    # 4. Pattern: "... in <Sector> in <Portfolio>" (e.g., "in Technology in Quantum Systems Fund")
    double_in = re.search(
        r"\bin\s+[a-zA-Z]+\s+in\s+(?:the\s+)?(.+?)(?:\?|$)",
        norm,
        re.IGNORECASE,
    )
    if double_in:
        candidate = double_in.group(1).strip().rstrip("?. ")
        if candidate and candidate.lower() not in _GENERIC_NAMES:
            return candidate

    # 5. Pattern: "in <name>" (e.g., "in Quantum Systems Fund")
    in_match = re.search(
        r"\bin\s+(?:the\s+)?(.+?)(?:\?|$)",
        norm,
        re.IGNORECASE,
    )
    if in_match:
        candidate = in_match.group(1).strip().rstrip("?. ")
        if candidate and candidate.lower() not in _GENERIC_NAMES:
            return candidate

    # 6. Fallback: text after last exposure keyword occurrence
    lower = norm.lower()
    last_pos = -1
    matched_kw = ""
    for kw in _EXPOSURE_KEYWORDS:
        pos = lower.rfind(kw)
        # On a tie prefer the longer keyword, so "sector exposures" is not cut to "sector exposure" + "s".
        if pos > last_pos or (pos == last_pos and pos >= 0 and len(kw) > len(matched_kw)):
            last_pos = pos
            matched_kw = kw

    if last_pos >= 0:
        remainder = norm[last_pos + len(matched_kw) :].strip().rstrip("?. ")
        # Remove leading prepositions
        remainder = re.sub(r"^(?:for|of|in)\s+(?:the\s+)?", "", remainder, flags=re.IGNORECASE).strip()
        if remainder:
            return remainder

    return None


def scenario_portfolio_text(question: str) -> Optional[str]:
    m = re.search(r"\b(?:for|of|on|in)\s+(?:the\s+)?(.+?)(?:\s+(?:under|if|when|with|after|following|given|assuming|using)\b|[?.!]*$)", question, re.IGNORECASE)
    candidate = m.group(1).strip() if m else ""
    if not candidate or re.match(r"(?:that|this|these|those|a|an|each|all|every|any)\b", candidate, re.IGNORECASE) or re.search(r"\bsectors?\b", candidate, re.IGNORECASE):
        return None
    return candidate
