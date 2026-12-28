import pytest

from app.ai import cache, limits, monitoring, provider


@pytest.fixture(autouse=True)
def clean_ai_state(monkeypatch, tmp_path):
    """Each test starts fresh, writes to a temporary folder and never waits."""
    cache.clear()
    limits.reset()
    monitoring.reset()
    provider.breaker.reset()
    monkeypatch.setattr(provider, "sleep", lambda _seconds: None)
    monkeypatch.setenv("READMATE_DATA_DIR", str(tmp_path))
    for name in ("AI_VERIFY", "AI_FALLBACK", "AI_TOOLS", "AI_CACHE", "AI_FALLBACK_MODEL", "AI_VERIFY_MODEL",
                 "AI_RATE_PER_MINUTE", "AI_RATE_PER_DAY", "AI_DAILY_TOKEN_BUDGET", "ADMIN_TOKEN"):
        monkeypatch.delenv(name, raising=False)
