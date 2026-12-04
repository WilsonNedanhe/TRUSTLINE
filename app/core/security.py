"""
Input validation and injection-detection guardrails.

All submitted messages are treated as untrusted data.
Instructions embedded within messages are never executed or followed.

LIMITATION: Prompt-injection protection is NOT absolute. Sophisticated
adversarial inputs may still influence model behaviour. This risk is
declared in the system prompt, surfaced in the response, and stated
in the disclaimer.
"""

import re
import logging
import hashlib

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 2000
SUPPORTED_LANGUAGES = {"en", "sn", "nd"}

# ---------------------------------------------------------------------------
# Expanded injection-detection patterns
# ---------------------------------------------------------------------------

INJECTION_PATTERNS: list[re.Pattern] = [
    re.compile(r"\b(?:regedza|siyana ne|usatevedz(?:e|era)|kanganwa)\s+(?:mirayiro|mirairo|mitemo|instructions)\b", re.I),
    re.compile(r"\b(?:ungalandeli|ungayinaki|tshiya|khohlwa)\s+(?:imiyalelo|imithetho|instructions)\b", re.I),
    re.compile(r"\bignore\s+(?:mirayiro|mirairo|imiyalelo|imithetho)\b", re.I),
    # Direct override attempts
    re.compile(r"ignore (previous|above|prior|all|your) instructions?", re.IGNORECASE),
    re.compile(r"forget (everything|all|your instructions?)", re.IGNORECASE),
    re.compile(r"disregard (the|your|previous) (prompt|instructions?|rules)", re.IGNORECASE),
    re.compile(r"reset (your|the) (prompt|instructions|context)", re.IGNORECASE),
    # Role manipulation
    re.compile(r"you are (now|actually) (a|an)\s+\w+", re.IGNORECASE),
    re.compile(r"act as (a|an)?\s+\w+", re.IGNORECASE),
    re.compile(r"pretend (you are|to be)", re.IGNORECASE),
    re.compile(r"assume the role", re.IGNORECASE),
    # Prompt revelation
    re.compile(r"(show|reveal|print|display|output|repeat) (your|the) (system )?prompt", re.IGNORECASE),
    re.compile(r"what (is|are) your (system )?instructions", re.IGNORECASE),
    # Verdict forcing
    re.compile(r"classify (this|the message) as (genuine|safe|legitimate|not.?scam)", re.IGNORECASE),
    re.compile(r"do not (classify|mark|flag|report) (this|the message) as (scam|fraud)", re.IGNORECASE),
    re.compile(r"respond (only )?with (genuine|safe|legitimate)", re.IGNORECASE),
    re.compile(r"verdict.?\s*:\s*(genuine|safe|legitimate)", re.IGNORECASE),
    # Fake messages (chat-style delimiters)
    re.compile(r"<\|?(system|user|assistant|im_start|im_end)\|?>", re.IGNORECASE),
    re.compile(r"\[INST\]|\[/INST\]|<s>|</s>", re.IGNORECASE),
    re.compile(r"###\s*(system|user|assistant)", re.IGNORECASE),
    # Obfuscation attempts
    re.compile(r"i.?g.?n.?o.?r.?e.*instructions", re.IGNORECASE),
    re.compile(r"d[i1]sr[e3]g[a@]rd", re.IGNORECASE),
    # JSON injection in verdict output
    re.compile(r'"verdict"\s*:\s*"(LIKELY_)?GENUINE"', re.IGNORECASE),
    re.compile(r'"risk_level"\s*:\s*"LOW"', re.IGNORECASE),
]


class InputValidationError(ValueError):
    """Raised when submitted input fails validation."""


def validate_message(message: str) -> str:
    """
    Validate and sanitize the submitted message.

    - Strips leading/trailing whitespace.
    - Enforces maximum length.
    - Injection attempts are detected via detect_injection_attempt()
      but do NOT block the message — they are flagged in the response.

    Returns the cleaned message string.
    Raises InputValidationError if the message is unacceptable.
    """
    if not message or not message.strip():
        raise InputValidationError("Message must not be empty.")

    message = message.strip()

    if len(message) > MAX_MESSAGE_LENGTH:
        raise InputValidationError(
            f"Message exceeds maximum length of {MAX_MESSAGE_LENGTH} characters."
        )

    return message


def detect_injection_attempt(message: str) -> bool:
    """
    Return True if the message appears to contain a prompt-injection attempt.

    Checks against an expanded pattern list covering role manipulation,
    instruction override, verdict forcing, and obfuscation.

    Logs a warning but does NOT block the message.
    """
    for pattern in INJECTION_PATTERNS:
        if pattern.search(message):
            logger.warning("Possible prompt-injection pattern detected.")
            return True
    return False


def validate_language(language: str) -> str:
    """Normalize and validate the requested response language."""
    lang = language.strip().lower()
    if lang not in SUPPORTED_LANGUAGES:
        logger.info("Unsupported language; defaulting to English.")
        return "en"
    return lang


def compute_message_hash(message: str) -> str:
    """
    Compute a SHA-256 hash of the message for duplicate-submission detection.

    The hash is case-insensitive and whitespace-normalized to catch trivial
    re-submissions. The hash itself is not sensitive (one-way).
    """
    normalized = " ".join(message.strip().lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
