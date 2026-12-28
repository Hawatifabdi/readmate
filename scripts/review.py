"""23. A person reviews what readers sent and what the checks flagged.

    python scripts/review.py                    list open items and feedback totals
    python scripts/review.py ID ok|wrong [note] record your verdict
"""
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.ai import review  # noqa: E402


def main():
    load_dotenv(ROOT / ".env")
    if len(sys.argv) >= 3:
        if sys.argv[2] not in ("ok", "wrong"):
            sys.exit("The verdict must be ok or wrong.")
        review.append("verdicts.jsonl", {"id": sys.argv[1], "verdict": sys.argv[2], "note": " ".join(sys.argv[3:])})
        print("Saved.")
        return
    done = {v["id"] for v in review.read("verdicts.jsonl")}
    for item in review.read("reviews.jsonl"):
        if item["id"] not in done:
            print(f"\n{item['id']}  [{item['task']}, {item['language']}]")
            for name in ("question", "answer", "note"):
                if item[name]:
                    print(f"  {name}: {item[name]}")
    events = review.read("feedback.jsonl")
    print("\nRatings:", dict(Counter(f"{e['task']}/{e['rating']}" for e in events if e["kind"] == "rating")))
    print("Automatic flags:", dict(Counter(f"{e['task']}/{e.get('error')}" for e in events if e["kind"] == "auto_flag")))


if __name__ == "__main__":
    main()
