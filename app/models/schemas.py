from enum import Enum
from pydantic import BaseModel, Field, field_validator
from app.core.security import validate_message, validate_language


class Verdict(str, Enum):
    SCAM = "SCAM"
    LIKELY_SCAM = "LIKELY_SCAM"
    UNCERTAIN = "UNCERTAIN"
    LIKELY_GENUINE = "LIKELY_GENUINE"


class Confidence(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AnalyzeRequest(BaseModel):
    message: str = Field(
        ...,
        description="The mobile-money or SMS message to analyze for fraud.",
        examples=["Your EcoCash wallet has been suspended. Send your PIN to 0772000000 to restore."],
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


class AnalyzeResponse(BaseModel):
    analysis_source: str = "LIVE_AI"
    verdict: Verdict = Field(..., description="Overall fraud classification.")
    confidence: Confidence = Field(..., description="Confidence level in the verdict.")
    red_flags: list[str] = Field(
        default_factory=list,
        description="Specific suspicious phrases or patterns identified.",
    )
    explanation: str = Field(
        ...,
        description="Plain-language explanation of why this verdict was assigned.",
    )
    recommended_actions: list[str] = Field(
        default_factory=list,
        description="Practical steps the recipient should take.",
    )
    language: str = Field(..., description="Language used in this response.")
    injection_attempt_detected: bool = Field(
        default=False,
        description="True if the submitted message appeared to contain a prompt-injection attempt.",
    )


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
