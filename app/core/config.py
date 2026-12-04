from pathlib import Path
from functools import lru_cache
from uuid import UUID
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # CAIMEx / AI layer
    caimex_api_key: str = ""
    caimex_base_url: str = "https://api.caimex.ai/v1"
    caimex_model: str = "caimex/auto"
    caimex_timeout: float = 30.0
    caimex_max_retries: int = 2

    # An administrator sets these only after reviewing the workspace policy
    # and validating transcription reliability for the exact model.
    screenshot_enabled: bool = False
    caimex_vision_model: str = ""
    screenshot_reviewed_workspace: UUID | None = None
    screenshot_hosting_country: str = ""

    # App
    app_env: str = "development"
    app_debug: bool = False
    log_level: str = "INFO"

    # Security — Rate limiting
    rate_limit_rpm: int = 10  # requests per minute per client
    rate_limit_global_rpm: int = 100  # global requests per minute
    rate_limit_concurrent: int = 5  # max concurrent AI inferences

    # Security — Request limits
    max_request_body_bytes: int = 16_384  # 16 KB

    # Security — CORS
    cors_origins: str = "http://localhost:5173"  # comma-separated in production

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins as a list. '*' means all origins in development."""
        if self.is_development and self.cors_origins == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()
