"""Application configuration loaded from environment variables / backend/.env."""
from functools import lru_cache

from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "PlanSmart API"
    environment: str = "development"

    database_url: str = "sqlite:///./plansmart.db"

    secret_key: str = "dev-only-insecure-key-change-me-0123456789abcdef"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Scheduling rules (minutes since midnight are derived from HH:MM strings)
    study_day_start: str = "08:00"
    study_day_end: str = "22:00"
    preferred_start: str = "16:00"
    session_minutes: int = 60

    # AI provider (Phase 7). The key must only ever come from the environment / backend/.env.
    ai_provider: Literal["none", "groq", "gemini"] = "none"
    ai_model: str | None = None
    ai_api_key: SecretStr | None = None
    ai_timeout_seconds: float = 30.0
    ai_max_retries: int = 2
    ai_retry_backoff_seconds: float = 1.0
    ai_max_output_tokens: int = 4096
    ai_max_requests_per_hour: int = 30

    @model_validator(mode="after")
    def _check_secret(self):
        weak = len(self.secret_key) < 32 or self.secret_key.startswith(("dev-only", "change-this"))
        if self.environment == "production" and weak:
            raise ValueError("SECRET_KEY must be a random value of at least 32 characters in production.")
        return self

    @property
    def resolved_ai_model(self) -> str:
        defaults = {"groq": "llama-3.3-70b-versatile", "gemini": "gemini-2.5-flash"}
        return (self.ai_model or "").strip() or defaults.get(self.ai_provider, "")

    @property
    def ai_key_value(self) -> str:
        return self.ai_api_key.get_secret_value().strip() if self.ai_api_key else ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
