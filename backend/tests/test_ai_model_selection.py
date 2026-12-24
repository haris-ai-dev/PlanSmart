"""The model must always belong to the ACTIVE provider, whatever else is in AI_MODEL / .env."""
import json

import pytest

from app.config import get_settings
from app.core.exceptions import AIConfigurationError
from app.services.ai_client import GeminiProvider, GroqProvider, get_ai_provider


def configure(monkeypatch, provider, ai_model="", groq_model="", gemini_model=""):
    for key, value in {"AI_PROVIDER": provider, "AI_API_KEY": "test-key-123", "AI_MODEL": ai_model,
                       "GROQ_MODEL": groq_model, "GEMINI_MODEL": gemini_model}.items():
        monkeypatch.setenv(key, value)
    get_settings.cache_clear()
    return get_settings()


def test_groq_keeps_a_groq_model_id_containing_a_slash(monkeypatch):
    configure(monkeypatch, "groq", ai_model="openai/gpt-oss-120b")
    provider = get_ai_provider()
    assert isinstance(provider, GroqProvider) and provider.model == "openai/gpt-oss-120b"
    _, headers, body = provider._request("system", "user")
    assert body["model"] == "openai/gpt-oss-120b" and headers["Authorization"] == "Bearer test-key-123"


def test_gemini_ignores_a_groq_model_left_in_ai_model(monkeypatch):
    settings = configure(monkeypatch, "gemini", ai_model="openai/gpt-oss-120b")
    assert settings.ai_model_ignored == "openai/gpt-oss-120b"
    provider = get_ai_provider()
    assert isinstance(provider, GeminiProvider) and provider.model == "gemini-2.5-flash"
    url, headers, body = provider._request("system", "user")
    assert url.endswith("/models/gemini-2.5-flash:generateContent")
    assert "test-key-123" not in url and headers["x-goog-api-key"] == "test-key-123"
    assert "openai" not in json.dumps(body) and "model" not in body


def test_groq_ignores_a_gemini_model_left_in_ai_model(monkeypatch):
    settings = configure(monkeypatch, "groq", ai_model="gemini-2.5-flash")
    assert settings.resolved_ai_model == "llama-3.3-70b-versatile" and settings.ai_model_ignored == "gemini-2.5-flash"


def test_provider_specific_setting_beats_generic_ai_model(monkeypatch):
    assert configure(monkeypatch, "gemini", ai_model="gemini-2.5-pro", gemini_model="gemini-2.0-flash").resolved_ai_model == "gemini-2.0-flash"
    assert configure(monkeypatch, "groq", ai_model="llama-3.1-8b-instant", groq_model="openai/gpt-oss-20b").resolved_ai_model == "openai/gpt-oss-20b"


def test_gemini_accepts_models_prefix_and_valid_generic_model(monkeypatch):
    assert configure(monkeypatch, "gemini", ai_model="models/gemini-2.5-pro").resolved_ai_model == "gemini-2.5-pro"
    assert configure(monkeypatch, "gemini").resolved_ai_model == "gemini-2.5-flash"


@pytest.mark.parametrize("provider,model", [("gemini", "gemini/../../evil"), ("groq", "a/b/c"), ("groq", "bad model!")])
def test_unsafe_model_ids_are_rejected(monkeypatch, provider, model):
    configure(monkeypatch, provider, **{"gemini_model" if provider == "gemini" else "groq_model": model})
    with pytest.raises(AIConfigurationError):
        get_ai_provider()
