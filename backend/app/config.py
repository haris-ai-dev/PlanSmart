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
    ai_model: str | None = None  # generic model; ignored if it belongs to a different provider
    groq_model: str | None = None  # optional per-provider overrides (take priority over AI_MODEL)
    gemini_model: str | None = None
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

    @staticmethod
    def _model_fits(provider: str, model: str) -> bool:
        """True if `model` looks like a model of `provider` (Gemini ids start with gemini/gemma)."""
        name = model.lower().removeprefix("models/")
        if provider == "gemini":
            return name.startswith(("gemini", "gemma"))
        if provider == "groq":
            return not name.startswith(("gemini", "models/"))
        return True

    @property
    def resolved_ai_model(self) -> str:
        """Model for the ACTIVE provider only: provider-specific setting, then a compatible AI_MODEL, then the default."""
        defaults = {"groq": "llama-3.3-70b-versatile", "gemini": "gemini-2.5-flash"}
        specific = {"groq": self.groq_model, "gemini": self.gemini_model}.get(self.ai_provider)
        for candidate in (specific, self.ai_model):
            model = (candidate or "").strip()
            if model and self._model_fits(self.ai_provider, model):
                return model.removeprefix("models/") if self.ai_provider == "gemini" else model
        return defaults.get(self.ai_provider, "")

    @property
    def ai_model_ignored(self) -> str | None:
        """The AI_MODEL value skipped because it belongs to another provider (None if it is used)."""
        model = (self.ai_model or "").strip()
        if model and self.ai_provider != "none" and not self._model_fits(self.ai_provider, model):
            return model
        return None

    @property
    def ai_key_value(self) -> str:
        return self.ai_api_key.get_secret_value().strip() if self.ai_api_key else ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


def insecure_secret_warning(settings: "Settings") -> str | None:
    """Message to log at startup when the JWT secret is a placeholder (tokens could then be forged)."""
    if settings.secret_key.startswith(("dev-only", "change-this")) or len(settings.secret_key) < 32:
        return "SECRET_KEY is missing or a placeholder. Set a long random SECRET_KEY in backend/.env before sharing or deploying this app."
    return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
