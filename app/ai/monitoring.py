"""19. Logging and monitoring. Only facts about requests are logged, never their text."""
import json
import logging
import threading
from collections import Counter

log = logging.getLogger("readmate.ai")
_lock = threading.Lock()
_counts = Counter()


def setup():
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)


def count(name: str, amount: int = 1):
    with _lock:
        _counts[name] += amount


def event(**fields):
    """One line per finished request. Pass only codes, numbers and names of things."""
    count("requests")
    count(f"outcome_{fields.get('outcome')}")
    count("total_ms", fields.get("ms", 0))
    log.info(json.dumps(fields))


def snapshot() -> dict:
    with _lock:
        data = dict(_counts)
    data["average_ms"] = data.get("total_ms", 0) // max(data.get("requests", 0), 1)
    return data


def reset():
    with _lock:
        _counts.clear()
