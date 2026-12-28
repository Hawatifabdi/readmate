"""3. Context management and 15. RAG (retrieval from the passage and trusted notes).

Trusted notes are .txt files in knowledge/en and knowledge/sw, one "word: meaning"
per line. Only add entries your team has checked.
"""
import re
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

from app.services.text_utils import split_sentences

KNOWLEDGE_DIR = Path(__file__).resolve().parents[2] / "knowledge"
FULL_PASSAGE_LIMIT = 6_000  # shorter passages are sent whole: nothing can be missed
CONTEXT_CHARS = 5_000


def relevant_sentences(text: str, query: str, top: int = 5) -> list:
    """Sentences most like the query, best first. Character n-grams suit Kiswahili word forms."""
    sentences = split_sentences(text)
    if not sentences or not query.strip():
        return []
    try:
        matrix = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform(sentences + [query])
    except ValueError:
        return []
    scores = (matrix[:-1] @ matrix[-1].T).toarray().ravel()
    order = sorted(range(len(sentences)), key=lambda i: -scores[i])
    return [sentences[i] for i in order[:top] if scores[i] > 0.05]


def select(text: str, task: str, question: str, history: list) -> tuple:
    """Return (context to send, whether it was shortened)."""
    if task not in ("voice_question", "define") or len(text) <= FULL_PASSAGE_LIMIT:
        return text, False
    query = " ".join([question] + [turn["question"] for turn in history[-1:]])
    sentences = split_sentences(text)
    wanted = set()
    for hit in relevant_sentences(text, query, top=12):
        i = sentences.index(hit)
        wanted.update(range(max(0, i - 1), min(len(sentences), i + 2)))  # keep neighbours
    chosen, size = [], 0
    for i in sorted(wanted):
        size += len(sentences[i])
        if size > CONTEXT_CHARS:
            break
        chosen.append(sentences[i])
    # If nothing matched, send everything rather than guess.
    return ("\n".join(chosen), True) if chosen else (text, False)


@lru_cache(maxsize=4)
def _glossary(language: str) -> dict:
    entries = {}
    for path in sorted((KNOWLEDGE_DIR / language).glob("*.txt")):
        for line in path.read_text(encoding="utf-8").splitlines():
            word, sep, meaning = line.partition(":")
            if sep and word.strip() and meaning.strip() and not line.startswith("#"):
                entries[word.strip().casefold()] = meaning.strip()
    return entries


def lookup_glossary(word: str, language: str) -> str:
    word = re.sub(r"^\W+|\W+$", "", word).casefold()
    entries = _glossary(language)
    return entries.get(word) or entries.get(word.rstrip("s"), "")
