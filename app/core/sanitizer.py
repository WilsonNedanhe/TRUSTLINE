"""
AI response sanitization.

The AI model — like the user message — is a source of untrusted output.
Even with prompt instructions, a model can emit telephone numbers, URLs,
or other contact details that were never verified. This module strips or
replaces such values from every user-facing text field before the
response leaves the service layer.

Policy
------
- Telephone numbers: removed unless they match a VERIFIED contact value.
- URLs: removed unless the domain is in VERIFIED_URL_DOMAINS.
- Everything else passes through unchanged.
- Never logs the text being sanitized.
"""

import re

from app.core.contacts import VERIFIED_CONTACTS

# ---------------------------------------------------------------------------
# Allowlists
# ---------------------------------------------------------------------------

# Contact values the AI is permitted to mention (from the verified registry)
_ALLOWED_CONTACT_VALUES = {c["value"] for c in VERIFIED_CONTACTS}  # {"*151#", "999"}

# Only officially-known domains may appear in recommendations
VERIFIED_URL_DOMAINS: list[str] = [
    # No third-party URLs are currently verified. Provider domains can be
    # added here only after checking the official source.
]

# ---------------------------------------------------------------------------
# Detection patterns
# ---------------------------------------------------------------------------

# International / E.164 and local phone number shapes
_PHONE_RE = re.compile(
    r"(?:\+?\d{1,3}[\s\-()]?)?(?:\d[\s\-()]?){6,14}\d"
)

# Zimbabwean national ID (XX-XXXXXX-X-XX and close variants)
_ID_RE = re.compile(r"\b\d{2}[\s\-]?\d{6,7}[\s\-]?[A-Z][\s\-]?\d{2}\b", re.IGNORECASE)

# Payment-card shaped digit runs (13–19 digits with separators)
_CARD_RE = re.compile(r"\b(?:\d[\s\-]?){12,18}\d\b")

# Any http(s) URL
_URL_RE = re.compile(r"\bhttps?://[^\s<>\"']+", re.IGNORECASE)

# Bare domain mentions like "visit econet.co.zw"
_BARE_DOMAIN_RE = re.compile(
    r"\b(?:[a-z0-9-]+\.)+(?:com|co\.zw|org|net|zw)\b", re.IGNORECASE
)

_PLACEHOLDER = "[removed]"


def _is_allowed_contact(token: str) -> bool:
    """True if the token is an exact verified contact value (e.g. *151#, 999)."""
    return token.strip() in _ALLOWED_CONTACT_VALUES


def _replace_phones(text: str) -> str:
    """Remove phone-shaped numbers, preserving verified contact codes."""

    def _sub(match: re.Match) -> str:
        token = match.group(0)
        if _is_allowed_contact(token):
            return token
        return _PLACEHOLDER

    return _PHONE_RE.sub(_sub, text)


def _replace_urls(text: str) -> str:
    """Remove URLs and bare domains unless the domain is verified."""

    def _allowed(url_or_domain: str) -> bool:
        lowered = url_or_domain.lower()
        return any(lowered.endswith(d) or f".{d}" in lowered for d in VERIFIED_URL_DOMAINS)

    def _sub_url(match: re.Match) -> str:
        return match.group(0) if _allowed(match.group(0)) else _PLACEHOLDER

    def _sub_domain(match: re.Match) -> str:
        return match.group(0) if _allowed(match.group(0)) else _PLACEHOLDER

    text = _URL_RE.sub(_sub_url, text)
    text = _BARE_DOMAIN_RE.sub(_sub_domain, text)
    return text


def _replace_cards_and_ids(text: str) -> str:
    text = _CARD_RE.sub(_PLACEHOLDER, text)
    text = _ID_RE.sub(_PLACEHOLDER, text)
    return text


def sanitize_text(text: str) -> str:
    """Sanitize a single user-facing text field."""
    if not text:
        return text
    result = _replace_phones(text)
    result = _replace_urls(result)
    result = _replace_cards_and_ids(result)
    return result


def sanitize_response_fields(
    *,
    red_flags: list[str],
    explanation: str,
    recommended_actions: list[str],
) -> tuple[list[str], str, list[str]]:
    """
    Sanitize the free-text fields of an AI analysis response.

    Returns (red_flags, explanation, recommended_actions) with any
    unverified phone numbers, URLs, card numbers, and national IDs removed.
    """
    clean_flags = [sanitize_text(f) for f in red_flags]
    clean_explanation = sanitize_text(explanation)
    clean_actions = [sanitize_text(a) for a in recommended_actions]
    return clean_flags, clean_explanation, clean_actions
