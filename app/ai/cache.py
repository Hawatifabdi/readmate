"""18. Caching. Answers are kept in memory only, for one hour, and never written to disk."""
import copy
import hashlib
import json
import threading
import time
from collections import OrderedDict

MAX_ENTRIES, TTL_SECONDS = 200, 3600
_store, _lock = OrderedDict(), threading.Lock()


def key(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


def get(cache_key: str):
    with _lock:
        item = _store.get(cache_key)
        if not item or time.monotonic() - item[0] > TTL_SECONDS:
            _store.pop(cache_key, None)
            return None
        _store.move_to_end(cache_key)
        return copy.deepcopy(item[1])


def put(cache_key: str, value: dict):
    with _lock:
        _store[cache_key] = (time.monotonic(), copy.deepcopy(value))
        _store.move_to_end(cache_key)
        while len(_store) > MAX_ENTRIES:
            _store.popitem(last=False)


def clear():
    with _lock:
        _store.clear()
