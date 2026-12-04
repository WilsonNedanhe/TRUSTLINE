from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Transcription(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)

    extracted_text: str = Field(max_length=6000)
    extraction_status: Literal["SUCCESS", "PARTIAL", "UNREADABLE"]

    @model_validator(mode="after")
    def check_readability(self) -> Self:
        visible = self.extracted_text.replace("[unreadable]", "").strip()
        if self.extraction_status == "UNREADABLE":
            if self.extracted_text:
                raise ValueError("Unreadable images require empty text")
        elif not visible or ("[unreadable]" in self.extracted_text and self.extraction_status == "SUCCESS"):
            raise ValueError("Status must match visible text")
        return self


class ExtractionResult(BaseModel):
    extracted_text: str
    extraction_status: Literal["SUCCESS", "PARTIAL", "UNREADABLE", "SERVICE_UNAVAILABLE"]
    warnings: list[str]
    model: str | None
    latency_ms: int | None
    analysis_source: Literal["LIVE_AI", "FALLBACK"]
