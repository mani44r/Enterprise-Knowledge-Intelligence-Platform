"""Shared Gemini client factory and API key validation."""

from functools import lru_cache

from google import genai
from google.genai import errors as genai_errors

from backend.config import get_settings


def validate_api_key_format(api_key: str) -> str | None:
    """Return a warning message if the key format looks wrong."""
    if not api_key or api_key == "your_gemini_api_key_here":
        return "GOOGLE_API_KEY is not set in .env"
    if api_key.startswith("AQ."):
        return (
            "This key format is not supported. Create a Google AI Studio API key at "
            "https://aistudio.google.com/apikey — it should start with AIza..."
        )
    if not api_key.startswith("AIza"):
        return (
            "Unexpected API key format. Use a Google AI Studio key starting with AIza..."
        )
    return None


@lru_cache
def get_gemini_client() -> genai.Client:
    settings = get_settings()
    if not settings.google_api_key:
        raise ValueError("GOOGLE_API_KEY is not set. Add it to your .env file.")

    warning = validate_api_key_format(settings.google_api_key)
    if warning:
        raise ValueError(warning)

    return genai.Client(api_key=settings.google_api_key)


def check_gemini_connection() -> dict:
    """Test Gemini API connectivity. Used by health checks."""
    settings = get_settings()
    if not settings.google_api_key:
        return {"ok": False, "error": "GOOGLE_API_KEY is not set in .env"}

    format_warning = validate_api_key_format(settings.google_api_key)
    if format_warning:
        return {"ok": False, "error": format_warning}

    try:
        client = genai.Client(api_key=settings.google_api_key)
        client.models.generate_content(
            model=settings.gemini_model,
            contents="Reply with OK",
        )
        return {"ok": True, "error": None}
    except genai_errors.ClientError as exc:
        if exc.code == 401:
            return {
                "ok": False,
                "error": (
                    "Invalid Gemini API key (401). Create a new key at "
                    "https://aistudio.google.com/apikey"
                ),
            }
        return {"ok": False, "error": str(exc)[:300]}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:300]}
