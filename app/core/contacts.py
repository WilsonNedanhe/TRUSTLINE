"""
Verified customer support contacts for TrustLine.

POLICY: Only add contacts that have been confirmed against an official provider
source.  Include the source URL as a comment.  Remove any contact that cannot
be verified.  Never surface unverified numbers to users or to the AI prompt.

Sources verified at time of writing
------------------------------------
EcoCash *151#   — https://www.econet.co.zw/ecocash  (USSD self-service)
ZRP 999         — https://www.zrp.gov.zw             (emergency line)
"""

from typing import TypedDict


class Contact(TypedDict):
    label: str
    value: str
    type: str          # "ussd" | "phone" | "web"
    provider: str


# ---------------------------------------------------------------------------
# Single source of truth for all verified contacts
# ---------------------------------------------------------------------------

VERIFIED_CONTACTS: list[Contact] = [
    {
        "label": "EcoCash fraud reporting",
        "value": "*151#",
        "type": "ussd",
        "provider": "Econet Zimbabwe",
    },
    {
        "label": "Zimbabwe Republic Police (emergency)",
        "value": "999",
        "type": "phone",
        "provider": "Zimbabwe Republic Police",
    },
]

# Formatted block injected into the AI system prompt
VERIFIED_CONTACTS_PROMPT_BLOCK: str = (
    "## Verified contacts\n"
    "Use ONLY these contacts in recommended_actions. Do not add any others.\n"
    + "\n".join(
        f"- {c['label']}: {c['value']} ({c['provider']})"
        for c in VERIFIED_CONTACTS
    )
)
