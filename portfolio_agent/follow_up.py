"""
Expand a short follow-up ("and for the Harbor Income Fund?") into a full question.

Deliberately narrow and rule-based: the message must be only an opening phrase plus one known name, and the
previous question must contain a name of the same kind, which is replaced. Otherwise nothing is changed.
"""

from __future__ import annotations

import re
from typing import List, Optional, Sequence

_FOLLOW_UP = re.compile(
    r"^\s*(?:and|also|what about|how about|same for|now)(?:\s+(?:for|in|of))?(?:\s+the)?\s+(.+?)\s*[?.!]*\s*$",
    re.IGNORECASE,
)
_GENERIC_ENDINGS = re.compile(r"\s+(?:fund|portfolio|sector)$", re.IGNORECASE)


def _forms(name: str) -> List[str]:
    """The full name and, when long enough to stay distinctive, the name without "Fund" or "Portfolio"."""
    short = _GENERIC_ENDINGS.sub("", name)
    return [name, short] if short != name and len(short.split()) > 1 else [name]


def expand_follow_up(question: str, previous: Optional[str], name_groups: Sequence[Sequence[str]]) -> Optional[str]:
    match = _FOLLOW_UP.match(question or "")
    if not match or not previous:
        return None
    asked = _GENERIC_ENDINGS.sub("", match.group(1)).lower()
    for names in name_groups:
        new = next((n for n in names if asked == _GENERIC_ENDINGS.sub("", n).lower()), None)
        if new is None:
            continue
        for old in names:
            for form in _forms(old):
                pattern = re.compile(rf"\b{re.escape(form)}\b", re.IGNORECASE)
                if pattern.search(previous):
                    return pattern.sub(lambda _: new, previous, count=1)
    return None
