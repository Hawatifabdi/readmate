"""23. Human-in-the-loop and 25. feedback.

Saved in instance/ (never committed):
  feedback.jsonl  ratings and automatic flags, with no passage, question or answer
  reviews.jsonl   answers a reader chose to send for a person to check
Read them with: python scripts/review.py
"""
import datetime
import json
import threading
import uuid
from collections import OrderedDict
from pathlib import Path

from app.ai import config, privacy

_lock = threading.Lock()
_recent = OrderedDict()  # answer_id -> facts about it, so feedback can be linked


def data_dir() -> Path:
    path = Path(config.text("READMATE_DATA_DIR", str(Path(__file__).resolve().parents[2] / "instance")))
    path.mkdir(parents=True, exist_ok=True)
    return path


def remember(facts: dict) -> str:
    answer_id = uuid.uuid4().hex
    with _lock:
        _recent[answer_id] = facts
        while len(_recent) > 500:
            _recent.popitem(last=False)
    return answer_id


def lookup(answer_id: str):
    return _recent.get(answer_id)


def append(name: str, record: dict):
    record = {"time": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), **record}
    try:
        with _lock, open(data_dir() / name, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        return False
    return True


def read(name: str) -> list:
    path = data_dir() / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def request_review(answer_id: str, question: str, answer: str, note: str) -> bool:
    facts = lookup(answer_id)
    if not facts:
        return False
    hide = privacy.Redactor().hide
    return append("reviews.jsonl", {"id": answer_id, **facts, "question": hide(question[:500]),
                                    "answer": hide(answer[:4000]), "note": hide(note[:500]), "status": "open"})
