"""Fixed reply text for messages that are answered without any tool (greetings, help, out of scope)."""

from typing import Dict, List

CONVERSATION_EXAMPLE_QUESTIONS: List[str] = [
    "How many portfolios do we have in total?",
    "What are the names of all active portfolios?",
    "Show me the top 5 holdings by cost basis in the Summit Leaders Fund",
    "What are the sector exposures for the Quantum Systems Fund?",
]

CONVERSATION_MESSAGES: Dict[str, str] = {
    "greeting": (
        "Hello! I'm your portfolio analytics assistant. I can answer questions about "
        "portfolios, holdings, securities and sectors, and calculate sector exposure. "
        "Try one of these:"
    ),
    "thanks": "You're welcome! Ask me another portfolio question whenever you're ready, for example:",
    "goodbye": "Goodbye! Come back any time you have a question about your portfolios.",
    "identity": (
        "I'm the Portfolio Analytics Agent, a prototype assistant for exploring a sample portfolio "
        "dataset. I turn your questions into read-only database queries and calculate equity sector exposure "
        "with a deterministic calculator. I'm not a person, and nothing I say is investment advice."
    ),
    "capabilities": "Here is what I can do with the sample portfolio dataset, and a few questions to start with:",
    "clarification": (
        "I'm not sure what you'd like to know. Could you name the portfolio, sector or measure you mean? "
        "For example:"
    ),
    "unsupported": (
        "That's outside what I can help with. I answer questions about the sample portfolios, their holdings, "
        "securities and sectors, and I can calculate sector exposure. For example:"
    ),
}

# Actual implemented features, shown for "what can you do?". Keep in step with the tools.
CAPABILITY_DETAILS: List[str] = [
    "Portfolio facts: how many portfolios there are, which are active, and total AUM for a target risk level.",
    "Holdings and securities: top holdings by cost basis for a portfolio, securities in a sector, and the average "
    "price per sector.",
    "Diversification: portfolios holding more than five sectors, and the Technology share of each portfolio's value.",
    "Sector exposure: a deterministic, equity-only sector breakdown for a named portfolio, with charts.",
    "Every database answer shows the read-only SQL that ran and its bound parameters. I cannot change data, "
    "and I do not give investment advice.",
]
CAPABILITY_MODE_GEMINI = (
    "Questions are translated to SQL by Gemini when it is available, with a safe rule-based fallback."
)
CAPABILITY_MODE_RULES = (
    "This instance uses the rule-based SQL generator only, so database questions work best when they match the "
    "topics above."
)

OUT_OF_SCOPE_MESSAGE = (
    "That's outside what I can help with. I answer questions about the sample portfolios, their holdings, "
    "securities and sectors, and I can calculate sector exposure."
)
