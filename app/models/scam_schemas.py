"""
Pydantic schemas for the Phase 4 scam-detection endpoint.

Kept separate from the original schemas.py so the two API surfaces
can evolve independently.
"""

from enum import Enum
from pydantic import BaseModel, Field, field_validator
from app.core.security import validate_message, validate_language


class Verdict(str, Enum):
    SCAM = "SCAM"
    LIKELY_SCAM = "LIKELY_SCAM"
    UNCERTAIN = "UNCERTAIN"
    LIKELY_GENUINE = "LIKELY_GENUINE"


class RiskLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    UNKNOWN = "UNKNOWN"


class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ScamAnalyzeRequest(BaseModel):
    message: str = Field(
        ...,
        description="The mobile-money or SMS message to analyse for fraud.",
        examples=[
            "Your EcoCash wallet has been suspended. Reply with your PIN to restore access immediately."
        ],
    )
    language: str = Field(
        default="en",
        description="Preferred response language: 'en' (English), 'sn' (Shona), 'nd' (Ndebele).",
    )

    @field_validator("message")
    @classmethod
    def sanitize_message(cls, v: str) -> str:
        return validate_message(v)

    @field_validator("language")
    @classmethod
    def normalize_language(cls, v: str) -> str:
        return validate_language(v)


class ScamAnalyzeResponse(BaseModel):
    verdict: Verdict = Field(..., description="Overall fraud classification.")
    risk_level: RiskLevel = Field(..., description="Assessed risk level if the user complies.")
    confidence: Confidence = Field(..., description="Confidence in the verdict.")
    red_flags: list[str] = Field(
        default_factory=list,
        description="Specific suspicious phrases or patterns identified.",
    )
    explanation: str = Field(
        ...,
        description="Plain-language explanation of the verdict.",
    )
    recommended_actions: list[str] = Field(
        default_factory=list,
        description="Practical steps the recipient should take.",
    )
    language: str = Field(..., description="Language used in this response.")
    disclaimer: str = Field(
        ...,
        description="Standard disclaimer reminding the user this is automated analysis.",
    )
    injection_attempt_detected: bool = Field(
        default=False,
        description="True if the submitted message appeared to contain a prompt-injection attempt.",
    )
    redaction_applied: bool = Field(
        default=False,
        description="True if sensitive information was redacted before transmission to CAIMEx.",
    )
    prompt_version: str = Field(
        ...,
        description="Version of the system prompt used for this analysis.",
    )
    analysis_source: str = Field(
        default="FALLBACK",
        description="LIVE_AI if the response came from CAIMEx; FALLBACK if the service was unavailable.",
    )
    fallback_reason: str | None = Field(
        default=None,
        description="Safe description of why the fallback was used. Null when analysis_source is LIVE_AI.",
    )
    model: str | None = Field(
        default=None,
        description="AI model identifier returned by the provider at runtime.",
    )
    latency_ms: int | None = Field(
        default=None,
        description="End-to-end CAIMEx round-trip time in milliseconds.",
    )
    prompt_tokens: int | None = Field(
        default=None,
        description="Prompt token count reported by the provider.",
    )
    completion_tokens: int | None = Field(
        default=None,
        description="Completion token count reported by the provider.",
    )


class ScamAnalyzeErrorResponse(BaseModel):
    error: str
    detail: str | None = None
