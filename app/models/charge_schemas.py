"""
Pydantic schemas for the Phase 8 Charge Explainer endpoint.

Financial amounts travel as strings to preserve exact decimal values
(never floats). All numeric inputs are validated: no negatives,
no non-finite values, no unsupported currencies.
"""

import re
from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator

from app.core.security import validate_language
from app.core.tariff_registry import (
    SUPPORTED_CURRENCIES,
    SUPPORTED_OPERATORS,
    SERVICE_CATEGORIES,
)

_AMOUNT_RE = re.compile(r"^\d+(?:\.\d{1,4})?$")


class ChargeStatus(str, Enum):
    VERIFIED_CHARGE = "VERIFIED_CHARGE"
    POTENTIAL_DISCREPANCY = "POTENTIAL_DISCREPANCY"
    INSUFFICIENT_INFORMATION = "INSUFFICIENT_INFORMATION"
    UNSUPPORTED_TARIFF = "UNSUPPORTED_TARIFF"


def validate_amount(v: str | None, field_name: str) -> str | None:
    """Shared amount validator: non-negative, finite, <= 4 decimals."""
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    cleaned = v.strip().replace(",", "")
    if not _AMOUNT_RE.match(cleaned):
        raise ValueError(
            f"{field_name} must be a non-negative number with at most 4 decimal "
            f"places (got: {v!r})."
        )
    return cleaned


_OPERATOR_ALIASES = {name.lower(): name for name in SUPPORTED_OPERATORS}
_SERVICE_ALIASES = {name.lower(): name for name in SERVICE_CATEGORIES}
_CURRENCY_ALIASES = {name.lower(): name for name in SUPPORTED_CURRENCIES}


class ManualChargeInput(BaseModel):
    """Structured manual input mode."""

    operator: str = Field(..., description="Econet, EcoCash, NetOne, or Telecel.")
    service_type: str = Field(..., description="Service category, e.g. send_money.")
    currency: str = Field(..., description="Currency of the deduction (USD or ZWG).")
    charged_amount: str | None = Field(
        default=None, description="The amount actually deducted, as a decimal string."
    )
    usage_quantity: str | None = Field(
        default=None, description="Usage quantity (minutes, SMS, MB...)."
    )
    usage_unit: str | None = Field(
        default=None, description="Unit of usage: minute, sms, MB, GB, etc."
    )
    transaction_amount: str | None = Field(
        default=None, description="Value of the underlying transaction, if applicable."
    )
    transaction_type: str | None = Field(
        default=None, description="e.g. wallet_to_wallet, bank_to_wallet."
    )
    transaction_date: str | None = Field(
        default=None, description="Date of the transaction (YYYY-MM-DD)."
    )

    @field_validator("operator")
    @classmethod
    def check_operator(cls, v: str) -> str:
        v = _OPERATOR_ALIASES.get(v.strip().lower(), "")
        if not v:
            raise ValueError(
                f"Unsupported operator {v!r}. Supported: {sorted(SUPPORTED_OPERATORS)}."
            )
        return v

    @field_validator("service_type")
    @classmethod
    def check_service(cls, v: str) -> str:
        v = _SERVICE_ALIASES.get(v.strip().lower(), "")
        if not v:
            raise ValueError(
                f"Unsupported service type {v!r}. Supported: {SERVICE_CATEGORIES}."
            )
        return v

    @field_validator("currency")
    @classmethod
    def check_currency(cls, v: str) -> str:
        v = _CURRENCY_ALIASES.get(v.strip().lower(), "")
        if not v:
            raise ValueError(
                f"Unsupported currency {v!r}. Supported: {sorted(SUPPORTED_CURRENCIES)}."
            )
        return v

    @field_validator("charged_amount", "transaction_amount", "usage_quantity")
    @classmethod
    def check_amounts(cls, v, info):
        return validate_amount(v, info.field_name)


class ChargeExplainRequest(BaseModel):
    """
    Either a pasted deduction notification (``message``) or structured
    manual input (``manual_input``) must be supplied — not both required.
    """

    message: str | None = Field(
        default=None,
        max_length=2000,
        description="The pasted deduction notification to explain.",
    )
    manual_input: ManualChargeInput | None = Field(
        default=None, description="Structured manual input (no AI extraction needed)."
    )
    language: str = Field(
        default="en",
        description="Response language: en, sn, or nd.",
    )

    @field_validator("language")
    @classmethod
    def normalize_language(cls, value: str) -> str:
        return validate_language(value)

    @model_validator(mode="after")
    def require_input(self) -> "ChargeExplainRequest":
        has_message = bool(self.message and self.message.strip())
        has_manual = self.manual_input is not None
        if not has_message and not has_manual:
            raise ValueError(
                "Provide either a deduction message or manual input details."
            )
        if has_message and has_manual:
            raise ValueError(
                "Provide either a message or manual input — not both."
            )
        if has_message:
            cleaned = self.message.strip()
            if len(cleaned) > 2000:
                raise ValueError("Message exceeds the 2000-character limit.")
            self.message = cleaned
        return self


class ChargeGuidance(BaseModel):
    explanation: str
    recommended_actions: list[str]
    missing_information: list[str]
    breakdown_labels: list[str]
    disclaimer: str
    complaint_draft: str | None


class ChargeExplainResponse(BaseModel):
    language: str = "en"
    localized_guidance: dict[str, ChargeGuidance] = Field(default_factory=dict)
    status: ChargeStatus
    operator: str | None = None
    service_type: str | None = None
    currency: str | None = None
    actual_charge: str | None = Field(
        default=None,
        description="The deducted amount, as reported. Null when unknown.",
    )
    expected_charge: str | None = Field(
        default=None,
        description="Tariff-derived expected charge. Null when it cannot be computed.",
    )
    difference: str | None = Field(
        default=None,
        description="actual − expected. Null when either side is missing.",
    )
    calculation_breakdown: list[dict] = Field(
        default_factory=list,
        description="Line-by-line deterministic calculation.",
    )
    tariff_source: str | None = Field(
        default=None, description="Official source URL of the applied tariff."
    )
    tariff_effective_date: str | None = Field(
        default=None, description="Effective date of the applied tariff."
    )
    tariff_verification: str | None = Field(
        default=None,
        description="Verification status of the applied tariff (SYNTHETIC_DEMO or VERIFIED).",
    )
    missing_information: list[str] = Field(
        default_factory=list,
        description="What the user must supply for a complete explanation.",
    )
    explanation: str
    recommended_actions: list[str] = Field(default_factory=list)
    complaint_draft: str | None = Field(
        default=None,
        description="Editable support enquiry draft when a discrepancy is detected.",
    )
    analysis_source: str = Field(
        default="FALLBACK",
        description="LIVE_AI, MANUAL_INPUT, or FALLBACK — where the extracted data came from.",
    )
    extracted_input: dict | None = Field(
        default=None,
        description=(
            "The billing information extracted from the message, for user "
            "review and correction. Null in manual input mode."
        ),
    )
    model: str | None = None
    latency_ms: int | None = None
    disclaimer: str


class ChargeExplainErrorResponse(BaseModel):
    error: str
    detail: str | None = None
