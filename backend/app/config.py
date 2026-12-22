"""Application configuration loaded from environment variables / backend/.env."""
from functools import lru_cache

from pydantic import model_validator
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

    # AI (implemented in Phase 7). Keys must only come from the environment.
    ai_provider: str = "none"  # none | groq | gemini
    groq_api_key: str | None = None
    gemini_api_key: str | None = None

    @model_validator(mode="after")
    def _check_secret(self):
        weak = len(self.secret_key) < 32 or self.secret_key.startswith(("dev-only", "change-this"))
        if self.environment == "production" and weak:
            raise ValueError("SECRET_KEY must be a random value of at least 32 characters in production.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
