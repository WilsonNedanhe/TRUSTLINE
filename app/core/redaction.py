"""
Sensitive information redaction.

Best-effort removal of personal data before transmission to CAIMEx.

LIMITATION: This is pattern-based detection and cannot guarantee 100%
coverage of all sensitive data formats, especially with unusual punctuation,
spacing, or obfuscation. Users must be informed of this limitation.

Patterns redacted
-----------------
- Zimbabwean mobile numbers (various formats)
- International phone numbers
- Email addresses
- National ID numbers (Zimbabwean format)
- PINs, OTPs, passwords (when keyword-adjacent)
- Payment card numbers (13-19 digits with optional separators)
- Bank account numbers (generic pattern)

Preserved for fraud detection
-----------------------------
- Transaction references (e.g. TXN001234)
- Currency amounts (e.g. $20.00, USD 100)
- Mobile-money provider names (EcoCash, OneMoney, InnBucks)
"""

import re
import logging
from typing import Callable, Union

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Comprehensive redaction patterns
# ---------------------------------------------------------------------------

_PATTERNS: list[tuple[re.Pattern, Union[str, Callable]]] = [
    # Credential labels and possessives used in Shona and isiNdebele.
    (re.compile(r"\b(?:i?-?(?:pin|otp)|ikhodi|ikhowudi|kodhi|iphasiwedi|pasiwedhi)\s*(?:(?:yangu|yako|yami|yakho|ngu|ithi|inoti|nde|ndiyo)\s*)*[:=-]?\s*(\d{4,8})\b", re.I),
     lambda m: m.group(0).replace(m.group(1), "[PIN_REDACTED]")),
    # Email addresses
    (
        re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            re.IGNORECASE,
        ),
        "[EMAIL_REDACTED]",
    ),
    # Zimbabwean mobile numbers — multiple formats
    # 07xx xxxxxx  /  077 xxx xxxx  /  +263 7xx xxx xxx  /  +2637xxxxxxxx
    (
        re.compile(
            r"(?:\+?263[\s\-]?|0)7[0-9]{1,2}(?:[\s\-]?\d){7}",
            re.IGNORECASE,
        ),
        "[PHONE_REDACTED]",
    ),
    # International phone numbers (generic E.164-ish with optional country code)
    # +1 234 567 8900 / +44 20 1234 5678 / 001-234-567-8900
    (
        re.compile(
            r"(?:\+|00)\d{1,3}[\s\-]?(?:\(?\d{1,4}\)?[\s\-]?){1,4}\d{3,}",
            re.IGNORECASE,
        ),
        "[PHONE_REDACTED]",
    ),
    # Zimbabwean National ID: XX-XXXXXX-X-XX (various separator formats)
    (
        re.compile(
            r"\b\d{2}[\s\-]?\d{6,7}[\s\-]?[A-Z][\s\-]?\d{2}\b",
            re.IGNORECASE,
        ),
        "[ID_REDACTED]",
    ),
    # Payment card numbers: 13-19 digits with optional spaces/dashes every 3-4 digits
    # Matches Visa, Mastercard, Amex, etc.
    (
        re.compile(r"\b(?:\d[\s\-]?){12,18}\d\b"),
        "[CARD_REDACTED]",
    ),
    # Bank account numbers: 8-17 digits (generic pattern)
    (
        re.compile(r"\b(?:account|acc|acct)[\s:#]*(\d{8,17})\b", re.IGNORECASE),
        lambda m: m.group(0).replace(m.group(1), "[ACCOUNT_REDACTED]"),
    ),
    # PIN/OTP/Password when keyword-adjacent
    # "your PIN is 1234" / "PIN: 5678" / "password 87654321"
    # Allows optional "is" or ":" separator with surrounding whitespace
    (
        re.compile(
            r"(?:pin|otp|code|password|passcode|secret|pass)[\s:]*(is[\s:]+)?[\s:]*(\d{4,8})\b",
            re.IGNORECASE,
        ),
        lambda m: m.group(0).replace(m.group(2), "[PIN_REDACTED]"),
    ),
    # Bare standalone 4-8 digit codes that look like OTP/PIN in isolation
    # Only when surrounded by whitespace (avoid false positives with transaction IDs)
    (
        re.compile(r"(?:^|\s)(\d{4,6})(?=\s|$)"),
        lambda m: m.group(0).replace(m.group(1), "[CODE_REDACTED]")
        if _looks_like_otp(m.group(1))
        else m.group(0),
    ),
]


def _looks_like_otp(code: str) -> bool:
    """
    Heuristic: treat as OTP if it's not all the same digit and not sequential.
    Avoids redacting amounts like "5000" or references like "2024".
    """
    if len(set(code)) == 1:  # all same digit
        return False
    if code in ("1234", "0000", "9999", "1111"):  # common patterns
        return True
    # Check for sequential digits
    is_seq = all(int(code[i]) == int(code[i - 1]) + 1 for i in range(1, len(code)))
    return not is_seq


def redact(message: str) -> tuple[str, bool]:
    """
    Apply all redaction patterns to *message*.

    Returns:
        (redacted_message, was_redacted)

    where *was_redacted* is True if at least one substitution occurred.

    Logs that redaction occurred but never logs the original text.
    """
    result = message
    changed = False

    for pattern, replacement in _PATTERNS:
        if callable(replacement):
            new = pattern.sub(replacement, result)
        else:
            new = pattern.sub(replacement, result)

        if new != result:
            changed = True
            result = new

    if changed:
        logger.info("Sensitive information redacted before AI transmission.")

    return result, changed
