"""1. Input validation and 2. input preprocessing."""
import re
import unicodedata

from app.ai import config
from app.ai.errors import AIError

# Control characters and invisible ones that can hide instructions inside pasted text.
_HIDDEN = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]"
                     "|[\U000e0000-\U000e007f]")


def clean(value: str) -> str:
    """Tidy text without changing its meaning.

    NFC is used on purpose: NFKC would turn "10²" into "102" and change a number.
    """
    value = unicodedata.normalize("NFC", value or "")
    value = _HIDDEN.sub("", value.replace("\r\n", "\n").replace("\r", "\n"))
    value = re.sub(r"(?<=[^\W\d_])-\n(?=[a-z])", "", value)   # words split across PDF lines
    value = re.sub(r"(?<![.!?:\n])\n(?=[a-z])", " ", value)   # lines wrapped mid-sentence
    value = re.sub(r"[^\S\n]+", " ", value)
    value = re.sub(r" ?\n ?", "\n", value)
    return re.sub(r"\n{3,}", "\n\n", value).strip()


def validate(text: str, task: str, question: str) -> tuple:
    """Return cleaned (text, question), or raise AIError."""
    if len(text) > config.MAX_PASSAGE_CHARS or len(question) > config.MAX_QUESTION_CHARS:
        raise AIError("ai_too_long", 413)
    text, question = clean(text), clean(question)
    if not any(c.isalpha() for c in text):
        raise AIError("ai_invalid", 400)
    if task == "define" and (len(question) > config.MAX_WORD_CHARS or len(question.split()) > 4
                             or not any(c.isalpha() for c in question)):
        raise AIError("ai_invalid", 400)
    if task == "voice_question" and not any(c.isalnum() for c in question):
        raise AIError("ai_invalid", 400)
    return text, question


def history(value) -> list:
    """4. Memory: keep only the last few well-formed turns sent by the browser."""
    turns = []
    for item in value if isinstance(value, list) else []:
        if isinstance(item, dict) and isinstance(item.get("question"), str) and isinstance(item.get("answer"), str):
            question, answer = clean(item["question"][:500]), clean(item["answer"][:800])
            if question and answer:
                turns.append({"question": question, "answer": answer})
    return turns[-config.MAX_HISTORY_TURNS:]
