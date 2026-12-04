"""
Red-flag grounding validation.

Every red flag surfaced to the user must be traceable to content that is
actually present in the sanitized message. This module drops flags whose
vocabulary has no overlap with the analyzed text, preventing the AI from
fabricating indicators that were not in the original message.

Matching strategy (deliberately lenient):
- Words of >= 3 characters are compared case-insensitively.
- Words of >= 5 characters match on a 5-character stem prefix, so
  "suspension" matches "suspended" and "urgency" matches "urgent".
- If every flag is dropped for a SCAM / LIKELY_SCAM verdict, a single
  generic grounded summary is kept so the user is never shown a scam
  verdict with an empty indicator list.
"""

import logging
import re

logger = logging.getLogger(__name__)

_WORD_RE = re.compile(r"[a-z0-9]+")

# Fraud-vocabulary stems that are considered grounded when the message
# contains a related term (the AI may phrase the flag more abstractly
# than the message does).
_CATEGORY_STEMS: dict[str, list[str]] = {
    "urgency": ["urgent", "immediate", "expir", "suspend", "deactiv", "block", "final", "now"],
    "credential request": ["pin", "otp", "password", "passcode", "code", "secret"],
    "phishing": ["link", "click", "url", "http", "www", "login", "verify"],
    "payment": ["send", "money", "transfer", "pay", "cash", "usd", "balance", "wallet"],
    "reward": ["won", "prize", "winner", "claim", "reward", "lotter", "promot"],
    "impersonation": ["agent", "support", "official", "represent", "manager", "admin"],
}

_GENERIC_FLAG = "Message contains fraud indicators identified by analysis"


def _stem(word: str) -> str:
    return word[:5] if len(word) >= 5 else word


def _tokens(text: str) -> set[str]:
    return {_stem(w) for w in _WORD_RE.findall(text.lower()) if len(w) >= 3}


def _flag_grounded(flag: str, message_tokens: set[str]) -> bool:
    flag_lower = flag.lower()

    # 1. Direct vocabulary overlap
    for word in _WORD_RE.findall(flag_lower):
        if len(word) >= 3 and _stem(word) in message_tokens:
            return True

    # 2. Category-based grounding (fraud vocabulary related to message terms)
    for category, stems in _CATEGORY_STEMS.items():
        if any(s in flag_lower for s in category.split()):
            if any(stem in message_tokens or _stem(stem) in message_tokens for stem in stems):
                return True
        # flag mentions e.g. "urgent" and message has a related stem
        if any(s in flag_lower for s in stems):
            if any(_stem(stem) in message_tokens for stem in stems):
                return True

    return False


def ground_red_flags(
    flags: list[str],
    sanitized_message: str,
    verdict: str,
    generic_flag: str = _GENERIC_FLAG,
) -> list[str]:
    """
    Filter *flags* down to those grounded in *sanitized_message*.

    For SCAM / LIKELY_SCAM verdicts where grounding removes every flag,
    a single generic indicator is substituted so the user still sees why
    the verdict was reached (without fabricated specifics).
    """
    if not flags:
        return []

    message_tokens = _tokens(sanitized_message)
    grounded = [f for f in flags if _flag_grounded(f, message_tokens)]

    dropped = len(flags) - len(grounded)
    if dropped:
        logger.info(
            "Dropped %d ungrounded red flag(s) for verdict=%s", dropped, verdict
        )

    if not grounded and verdict in ("SCAM", "LIKELY_SCAM"):
        return [generic_flag]

    return grounded
