"""HTTP clients for the supported AI providers (Groq and Gemini).

Handles authentication, timeouts, retries with back-off and error mapping. The API key is only
ever sent to the provider in a request header and is never logged or returned to the frontend.
"""
import logging
import re
import time
from abc import ABC, abstractmethod

import httpx

from app.config import get_settings
from app.core.exceptions import (
    AIConfigurationError, AIInvalidResponseError, AIRateLimitedError, AIServiceUnavailableError,
)

logger = logging.getLogger("plansmart.ai")
_TRANSPORT: httpx.BaseTransport | None = None  # tests inject httpx.MockTransport here


class AIProvider(ABC):
    name = "base"
    # Allowed characters in the model id. Groq ids contain "/" (e.g. openai/gpt-oss-120b); Gemini ids go
    # into the request URL path, so "/" is not allowed there.
    model_pattern = re.compile(r"^[A-Za-z0-9._\-]+$")

    def __init__(self, api_key: str, model: str, timeout: float, max_retries: int, backoff: float, max_tokens: int):
        if not self.model_pattern.match(model):
            raise AIConfigurationError("AI_MODEL contains invalid characters. Check backend/.env.", code="AI_CONFIGURATION_ERROR")
        self._api_key, self.model, self.timeout = api_key, model, timeout
        self.max_retries, self.backoff, self.max_tokens = max_retries, backoff, max_tokens

    @abstractmethod
    def _request(self, system: str, user: str) -> tuple[str, dict, dict]:
        """Return (url, headers, json_body)."""

    @abstractmethod
    def _extract(self, data: dict) -> tuple[str, dict]:
        """Return (text, usage) from a successful provider response."""

    def complete_json(self, system: str, user: str, purpose: str = "") -> str:
        """Send one prompt and return the model's raw JSON text. Retries temporary failures."""
        url, headers, body = self._request(system, user)
        attempts = self.max_retries + 1
        failure, retry_after = "unavailable", None
        for attempt in range(1, attempts + 1):
            started = time.perf_counter()
            try:
                with httpx.Client(timeout=self.timeout, transport=_TRANSPORT) as client:
                    resp = client.post(url, headers=headers, json=body)
            except httpx.TimeoutException:
                failure, retry_after = "timeout", None
            except httpx.RequestError:
                failure, retry_after = "network", None
            else:
                ms = (time.perf_counter() - started) * 1000
                code = resp.status_code
                if code == 200:
                    text, usage = self._extract(self._json(resp))
                    logger.info("AI call ok provider=%s model=%s purpose=%s attempt=%d ms=%.0f usage=%s",
                                self.name, self.model, purpose, attempt, ms, usage)
                    return text
                if code in (401, 403):
                    raise AIConfigurationError("The AI provider rejected the API key. Check AI_API_KEY in backend/.env.", code="AI_INVALID_API_KEY")
                if code == 404:
                    raise AIConfigurationError(f"The AI model '{self.model}' was not found. Check AI_MODEL in backend/.env.", code="AI_MODEL_NOT_FOUND")
                if code == 429:
                    failure = "rate_limit"
                    retry_after = _retry_after(resp)
                elif code >= 500:
                    failure, retry_after = "server", None
                else:
                    logger.warning("AI call rejected provider=%s status=%s purpose=%s", self.name, code, purpose)
                    if "json_validate_failed" in resp.text:
                        raise AIInvalidResponseError("The AI could not produce a valid structured answer. Please try again.")
                    raise AIServiceUnavailableError("The AI provider could not process the request. Please try again.")
            logger.warning("AI call failed provider=%s purpose=%s attempt=%d/%d reason=%s", self.name, purpose, attempt, attempts, failure)
            if attempt < attempts:
                time.sleep(min(retry_after if retry_after is not None else self.backoff * attempt, 10))
        if failure == "rate_limit":
            raise AIRateLimitedError("The AI provider's free usage limit was reached. Please try again in a minute.", retry_after=int(retry_after or 60))
        raise AIServiceUnavailableError("The AI service is not responding right now. Please try again in a moment.")

    @staticmethod
    def _json(resp: httpx.Response) -> dict:
        try:
            data = resp.json()
        except ValueError:
            raise AIInvalidResponseError("The AI provider returned an unreadable response. Please try again.")
        if not isinstance(data, dict):
            raise AIInvalidResponseError("The AI provider returned an unexpected response. Please try again.")
        return data


def _retry_after(resp: httpx.Response) -> float | None:
    try:
        return float(resp.headers.get("retry-after", ""))
    except ValueError:
        return None


class GroqProvider(AIProvider):
    name = "groq"
    model_pattern = re.compile(r"^[A-Za-z0-9._\-]+(/[A-Za-z0-9._\-]+)?$")
    url = "https://api.groq.com/openai/v1/chat/completions"

    def _request(self, system, user):
        headers = {"Authorization": f"Bearer {self._api_key}", "Content-Type": "application/json"}
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.3,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }
        return self.url, headers, body

    def _extract(self, data):
        try:
            choice = data["choices"][0]
            text = choice["message"]["content"]
        except (KeyError, IndexError, TypeError):
            raise AIInvalidResponseError("The AI returned an empty answer. Please try again.")
        if choice.get("finish_reason") == "length":
            raise AIInvalidResponseError("The AI answer was cut off. Please try again with fewer days.")
        if not isinstance(text, str) or not text.strip():
            raise AIInvalidResponseError("The AI returned an empty answer. Please try again.")
        return text, data.get("usage") or {}


class GeminiProvider(AIProvider):
    name = "gemini"
    base = "https://generativelanguage.googleapis.com/v1beta/models"

    def _request(self, system, user):
        headers = {"x-goog-api-key": self._api_key, "Content-Type": "application/json"}
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {"temperature": 0.3, "maxOutputTokens": max(self.max_tokens, 8192), "responseMimeType": "application/json"},
        }
        return f"{self.base}/{self.model}:generateContent", headers, body

    def _extract(self, data):
        try:
            cand = data["candidates"][0]
            text = "".join(p.get("text", "") for p in cand["content"]["parts"])
        except (KeyError, IndexError, TypeError):
            raise AIInvalidResponseError("The AI returned an empty or blocked answer. Please try again.")
        if cand.get("finishReason") == "MAX_TOKENS":
            raise AIInvalidResponseError("The AI answer was cut off. Please try again with fewer days.")
        if not text.strip():
            raise AIInvalidResponseError("The AI returned an empty answer. Please try again.")
        return text, data.get("usageMetadata") or {}


def get_ai_provider() -> AIProvider:
    s = get_settings()
    if s.ai_provider == "none" or not s.ai_key_value:
        raise AIConfigurationError("AI is not configured on the server. Set AI_PROVIDER and AI_API_KEY in backend/.env.")
    if s.ai_model_ignored:
        logger.warning("AI_MODEL '%s' does not belong to provider '%s' and was ignored; using '%s'. "
                       "Set %s_MODEL to choose a model for this provider.",
                       s.ai_model_ignored, s.ai_provider, s.resolved_ai_model, s.ai_provider.upper())
    cls = {"groq": GroqProvider, "gemini": GeminiProvider}[s.ai_provider]
    return cls(s.ai_key_value, s.resolved_ai_model, s.ai_timeout_seconds, s.ai_max_retries,
               s.ai_retry_backoff_seconds, s.ai_max_output_tokens)


def ai_is_configured() -> bool:
    s = get_settings()
    return s.ai_provider != "none" and bool(s.ai_key_value)
