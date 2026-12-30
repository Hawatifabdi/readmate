"""All AI settings, read from .env each time so tests and restarts stay simple."""
import os

DEFAULT_MODEL = "gemini-3.8-flash"
LITE_MODEL = "gemini-3.5-flash-lite"  # cheaper, with a larger free allowance
MAX_PASSAGE_CHARS = 20_000
MAX_QUESTION_CHARS = 500
MAX_WORD_CHARS = 60
MAX_HISTORY_TURNS = 3
ATTEMPT_TIMEOUT = 30        # seconds for one request
TOTAL_DEADLINE = 75         # seconds for everything one user request may do
PROMPT_VERSION = "2"        # change this when prompts change, so old cache entries are ignored


def text(name: str, default: str = "") -> str:
    return os.getenv(name, "").strip() or default


def number(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, "").strip() or default)
    except ValueError:
        return default


def switch(name: str, default: bool = True) -> bool:
    value = os.getenv(name, "").strip().lower()
    return default if not value else value in ("1", "on", "true", "yes")


def model() -> str:
    return text("AI_MODEL", DEFAULT_MODEL)


def fallback_model() -> str:
    value = text("AI_FALLBACK_MODEL", LITE_MODEL)
    return "" if value.lower() in ("off", "none") else value


def verify_model() -> str:
    return text("AI_VERIFY_MODEL", LITE_MODEL)
