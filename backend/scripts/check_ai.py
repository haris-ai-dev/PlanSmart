"""Live connectivity check for the configured AI provider.

Run from the backend folder:   python -m scripts.check_ai
Sends one tiny request, prints the result and never prints the API key.
"""
import sys

from app.config import get_settings
from app.core.exceptions import AppError
from app.services.ai_client import get_ai_provider
from app.services.ai_service import parse_json_object


def main() -> int:
    settings = get_settings()
    print(f"Provider: {settings.ai_provider} | Model: {settings.resolved_ai_model or '-'} | Timeout: {settings.ai_timeout_seconds}s")
    try:
        provider = get_ai_provider()
        raw = provider.complete_json("Reply with a JSON object only.", 'Return exactly {"status":"ok"} as JSON.', purpose="connectivity_check")
        data = parse_json_object(raw)
    except AppError as exc:
        print(f"FAILED [{exc.code}]: {exc.message}")
        return 1
    print(f"SUCCESS: the provider answered with {data}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
