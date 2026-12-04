"""
CAIMEx billing-information extraction for the Charge Explainer.

Pipeline
--------
1. Redact the user message (reusing the Phase 7 redaction engine).
2. Detect prompt injection (flag, never block).
3. Send to CAIMEx with the versioned extraction prompt.
4. Offer a `lookup_expected_charge` tool so a tool-capable model can
   request the authoritative deterministic calculation while extracting.
5. Parse + Pydantic-validate the extracted JSON; null anything missing.
6. On ANY failure, return None — the API layer falls back to manual
   input or INSUFFICIENT_INFORMATION. The AI never invents values.

The backend re-runs the deterministic engine itself regardless of any
tool call — CAIMEx can explain results but never supply the amounts.
"""

import json
import logging
import re
import time
from typing import Any

from openai import AsyncOpenAI, APITimeoutError, APIConnectionError, RateLimitError, OpenAIError
from pydantic import BaseModel, Field, field_validator

from app.core.config import get_settings
from app.core.redaction import redact
from app.core.security import detect_injection_attempt
from app.core.sanitizer import sanitize_text
from app.core.charge_prompts import CHARGE_EXTRACTION_SYSTEM_PROMPT
from app.core.tariff_registry import (
    SUPPORTED_CURRENCIES,
    SUPPORTED_OPERATORS,
    SERVICE_CATEGORIES,
)

logger = logging.getLogger(__name__)

_RETRYABLE = (APITimeoutError, APIConnectionError, RateLimitError)
_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```")

_MAX_TOOL_TURNS = 3

_OPERATOR_ALIASES = {name.lower(): name for name in SUPPORTED_OPERATORS}
_SERVICE_ALIASES = {name.lower(): name for name in SERVICE_CATEGORIES}
_CURRENCY_ALIASES = {name.lower(): name for name in SUPPORTED_CURRENCIES}


class ExtractedBillingInfo(BaseModel):
    """Validated extraction result. Every field may be None."""

    operator: str | None = None
    service_type: str | None = None
    charged_amount: str | None = None
    currency: str | None = None
    usage_quantity: str | None = None
    usage_unit: str | None = None
    transaction_amount: str | None = None
    transaction_type: str | None = None
    transaction_date: str | None = None
    missing_information: list[str] = Field(default_factory=list)

    @field_validator("operator")
    @classmethod
    def _op(cls, v):
        if v is None:
            return None
        return _OPERATOR_ALIASES.get(str(v).strip().lower())

    @field_validator("service_type")
    @classmethod
    def _svc(cls, v):
        if v is None:
            return None
        return _SERVICE_ALIASES.get(str(v).strip().lower())

    @field_validator("currency")
    @classmethod
    def _cur(cls, v):
        if v is None:
            return None
        return _CURRENCY_ALIASES.get(str(v).strip().lower())

    @field_validator(
        "charged_amount", "usage_quantity", "transaction_amount"
    )
    @classmethod
    def _amount(cls, v):
        if v is None:
            return None
        cleaned = str(v).strip().replace(",", "").replace("$", "")
        if not re.match(r"^\d+(?:\.\d{1,4})?$", cleaned):
            logger.info("Dropping unparseable extracted amount %r.", v)
            return None
        return cleaned


# Tool offered to tool-capable models. The executor runs the
# deterministic engine; the result is advisory context for the model's
# explanation only — the API layer recomputes authoritatively.
_TOOL_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "lookup_expected_charge",
            "description": (
                "Get the authoritative expected charge for a service under the "
                "published tariff. Use this to reference correct amounts in your "
                "explanation. You cannot override the result."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "operator": {"type": "string"},
                    "service_type": {"type": "string"},
                    "currency": {"type": "string"},
                    "usage_quantity": {"type": "string"},
                    "transaction_amount": {"type": "string"},
                },
                "required": ["operator", "service_type", "currency"],
            },
        },
    }
]


def _execute_lookup_tool(args: dict) -> dict:
    """Run the deterministic engine for a tool call. Backend-authoritative."""
    from app.services.charge_engine import calculate_expected_charge  # local import: avoid cycle

    result = calculate_expected_charge(
        operator=args.get("operator", ""),
        service_type=args.get("service_type", ""),
        currency=args.get("currency", ""),
        usage_quantity=None,
        transaction_amount=None,
    )
    return {
        "status": result.status,
        "expected_charge": str(result.expected_charge) if result.expected_charge else None,
        "note": "Deterministic backend calculation. The AI must not modify these values.",
    }


def _strip_fences(text: str) -> str:
    match = _FENCE_RE.search(text)
    return match.group(1) if match else text.strip()


def _sanitize_extraction_payload(data: dict) -> dict:
    """Remove any phone numbers/URLs the model may have emitted."""
    clean = dict(data)
    for key in ("missing_information",):
        if isinstance(clean.get(key), list):
            clean[key] = [sanitize_text(str(x)) for x in clean[key]]
    return clean


class ExtractionOutcome(BaseModel):
    info: ExtractedBillingInfo | None = None
    injection_attempt_detected: bool = False
    redaction_applied: bool = False
    model: str | None = None
    latency_ms: int | None = None
    tool_used: bool = False
    reason: str | None = None


async def extract_billing_info(message: str) -> ExtractionOutcome:
    """
    Extract billing information from a raw user message via CAIMEx.

    Returns an ExtractionOutcome; info is None on any failure, with a
    safe reason string.
    """
    settings = get_settings()

    injection_detected = detect_injection_attempt(message)
    redacted, redaction_applied = redact(message)

    outcome = ExtractionOutcome(
        injection_attempt_detected=injection_detected,
        redaction_applied=redaction_applied,
    )

    if not settings.caimex_api_key:
        outcome.reason = "Service not configured for live extraction."
        return outcome

    user_content = (
        "Extract the billing information from this deduction notification:\n"
        f'"""\n{redacted}\n"""'
    )

    async with AsyncOpenAI(
        api_key=settings.caimex_api_key,
        base_url=settings.caimex_base_url,
        timeout=settings.caimex_timeout,
        max_retries=0,
    ) as client:
        t0 = time.perf_counter()
        try:
            messages = [
                {"role": "system", "content": CHARGE_EXTRACTION_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ]

            for _turn in range(_MAX_TOOL_TURNS):
                completion = await client.chat.completions.create(
                    model=settings.caimex_model,
                    temperature=0.0,
                    messages=messages,
                    tools=_TOOL_SCHEMA,
                )

                choice = completion.choices[0]

                # Handle tool calls (if the model supports them)
                tool_calls = getattr(choice.message, "tool_calls", None)
                if tool_calls:
                    outcome.tool_used = True
                    messages.append(choice.message)
                    for tc in tool_calls:
                        try:
                            args = json.loads(tc.function.arguments or "{}")
                        except json.JSONDecodeError:
                            args = {}
                        messages.append(
                            {
                                "role": "tool",
                                "tool_call_id": tc.id,
                                "content": json.dumps(_execute_lookup_tool(args)),
                            }
                        )
                    continue

                # Final content
                outcome.latency_ms = int((time.perf_counter() - t0) * 1000)
                outcome.model = getattr(completion, "model", settings.caimex_model)

                raw = choice.message.content or "{}"
                data = json.loads(_strip_fences(raw))
                validated = ExtractedBillingInfo.model_validate(
                    _sanitize_extraction_payload(data)
                )
                outcome.info = validated
                return outcome

            # Ran out of tool turns — treat as failure
            outcome.reason = "The extraction service did not complete. Please try again."
            return outcome

        except _RETRYABLE:
            logger.warning("CAIMEx extraction transient failure.")
            outcome.reason = "The extraction service is temporarily unreachable. Please try again shortly."
            return outcome
        except OpenAIError:
            logger.exception("CAIMEx extraction failed.")
            outcome.reason = "The extraction service is temporarily unavailable. Please try again shortly."
            return outcome
        except (json.JSONDecodeError, ValueError):
            logger.warning("CAIMEx extraction returned unparseable JSON.")
            outcome.reason = "The extraction service returned an unreadable response. Please try again."
            return outcome
