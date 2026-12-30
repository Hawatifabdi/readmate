"""13. Rate limiting and 24. token and cost management.

Counts live in memory: they reset on restart and suit one server process.
"""
import datetime
import threading
import time
from collections import defaultdict, deque

from app.ai import config
from app.ai.errors import AIError

_lock = threading.Lock()
_hits = defaultdict(deque)
_usage = {"day": "", "input": 0, "output": 0}


def reset():
    with _lock:
        _hits.clear()
        _usage.update(day="", input=0, output=0)


def allow_request(client: str) -> bool:
    """Per-device limits for one minute and one day."""
    now = time.monotonic()
    with _lock:
        hits = _hits[client]
        while hits and now - hits[0] > 86_400:
            hits.popleft()
        if (len(hits) >= config.number("AI_RATE_PER_DAY", 200)
                or sum(now - t < 60 for t in hits) >= config.number("AI_RATE_PER_MINUTE", 12)):
            return False
        hits.append(now)
        return True


def usage() -> dict:
    today = datetime.date.today().isoformat()
    if _usage["day"] != today:
        _usage.update(day=today, input=0, output=0)
    cost = (_usage["input"] * float(config.text("AI_PRICE_INPUT_PER_M", "1.50"))
            + _usage["output"] * float(config.text("AI_PRICE_OUTPUT_PER_M", "7.50"))) / 1_000_000
    return {**_usage, "budget": config.number("AI_DAILY_TOKEN_BUDGET", 500_000),
            "estimated_cost_usd": round(cost, 4)}


def check_budget(payload: dict):
    """Refuse before sending if the request would pass today's token budget."""
    estimate = len(str(payload.get("contents", ""))) // 4
    with _lock:
        current = usage()
        if current["input"] + current["output"] + estimate > current["budget"]:
            raise AIError("ai_budget", 429)


def record_usage(metadata):
    if not isinstance(metadata, dict):
        return
    with _lock:
        usage()
        _usage["input"] += int(metadata.get("promptTokenCount") or 0)
        _usage["output"] += int(metadata.get("candidatesTokenCount") or 0) + int(metadata.get("thoughtsTokenCount") or 0)
