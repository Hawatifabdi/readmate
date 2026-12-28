"""20. AI evaluation: accuracy, "not in the passage" honesty, consistency, speed and tokens.

    python scripts/evaluate.py              all cases once
    python scripts/evaluate.py --repeat 3   also measure consistency
    python scripts/evaluate.py --limit 2    spend less of your daily allowance
Writes eval/report.md. The checks are simple word matches: still read the answers.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.ai import limits  # noqa: E402
from app.services.ai_service import AIError, assist_text  # noqa: E402

PAUSE_SECONDS = 15  # each case can use two requests; stay under free-tier limits


def says(phrase: str, answer: str) -> bool:
    """Whole words only, so "2" is not found inside "24"."""
    return bool(re.search(rf"(?<!\w){re.escape(phrase.casefold())}(?!\w)", answer))


def score(case: dict, reply: dict) -> list:
    """What is wrong with this answer. Empty means it passed."""
    answer = reply["result"].casefold()
    wrong = []
    if "found" in case and reply.get("found_in_passage") != case["found"]:
        wrong.append(f"found_in_passage should be {case['found']}")
    wrong += [f"missing {options[0]!r}" for options in case["must"] if not any(says(o, answer) for o in options)]
    wrong += [f"should not say {bad!r}" for bad in case["must_not"] if says(bad, answer)]
    return wrong


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=1)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    load_dotenv(ROOT / ".env")
    os.environ.update(AI_CACHE="off", AI_FALLBACK="off")  # measure the model, not stored or copied text
    cases = json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))[:args.limit]
    lines, passed, runs, consistent, times = ["# AI evaluation", ""], 0, 0, 0, []
    for case in cases:
        passage = (ROOT / case["passage"]).read_text(encoding="utf-8").strip()
        results = []
        for _ in range(args.repeat):
            started = time.monotonic()
            try:
                reply = assist_text(passage, case["task"], case.get("question", ""), case["language"])
                if reply.get("mock"):
                    sys.exit("Set AI_PROVIDER=gemini and AI_API_KEY in .env first.")
                wrong, answer = score(case, reply), reply["result"]
            except AIError as exc:
                wrong, answer = [exc.key], ""
            times.append(time.monotonic() - started)
            results.append(not wrong)
            runs += 1
            passed += not wrong
            lines += [f"## {case['id']}: {'PASS' if not wrong else 'FAIL ' + '; '.join(wrong)}", "", answer, ""]
            print(case["id"], "PASS" if not wrong else wrong)
            time.sleep(PAUSE_SECONDS)
        consistent += len(set(results)) == 1
    tokens = limits.usage()
    summary = [f"Passed {passed} of {runs} ({passed / max(runs, 1):.0%}).",
               f"Same outcome on every repeat: {consistent} of {len(cases)} cases.",
               f"Average seconds: {sum(times) / max(len(times), 1):.1f}.",
               f"Tokens in/out: {tokens['input']}/{tokens['output']}, estimated ${tokens['estimated_cost_usd']}.", ""]
    (ROOT / "eval" / "report.md").write_text("\n".join(lines[:2] + summary + lines[2:]), encoding="utf-8")
    print("\n".join(summary))


if __name__ == "__main__":
    main()
