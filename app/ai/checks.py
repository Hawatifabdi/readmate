"""6. Output validation, 7. semantic validation and 9. hallucination detection.

These rules run on every real answer. They catch changed numbers, lost warnings,
invented names, made-up quotes and wrong language. They cannot prove an answer is
true, which is why a second model also reviews it and people can report it.
"""
import json
import re

from app.ai import privacy
from app.ai.errors import AIError
from app.services.text_utils import split_sentences


def _clean(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AIError("ai_bad_reply")
    value = re.sub(r"\*\*(.+?)\*\*", r"\1", value)           # stray Markdown bold
    return re.sub(r"(?m)^\s*#{1,6}\s+", "", value).strip()   # and headings


def parse_json(raw: str) -> dict:
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip())
    try:
        data = json.loads(raw)
    except ValueError:
        raise AIError("ai_bad_reply") from None
    if not isinstance(data, dict):
        raise AIError("ai_bad_reply")
    return data


def parse_reply(raw: str, task: str, language: str) -> dict:
    """Check the reply has the agreed format before the screen sees it."""
    data = parse_json(raw)
    reply = {"task": task, "language": language}
    if task == "visual_outline":
        steps = data.get("steps")
        if not isinstance(steps, list) or not 1 <= len(steps) <= 12:
            raise AIError("ai_bad_reply")
        labels = [_clean(s) for s in steps]
        reply.update(outline(_clean(data.get("title")), labels))
        return reply
    reply["result"] = _clean(data.get("result"))
    if task == "voice_question":
        found, evidence = data.get("found_in_passage"), data.get("evidence", [])
        if not isinstance(found, bool) or not isinstance(evidence, list):
            raise AIError("ai_bad_reply")
        reply["found_in_passage"] = found
        reply["evidence"] = [e.strip() for e in evidence if isinstance(e, str) and e.strip()]
    return reply


def outline(title: str, labels: list) -> dict:
    return {"title": title, "steps": [{"id": i, "label": label} for i, label in enumerate(labels, 1)],
            "result": "\n".join([title, *(f"{i}. {label}" for i, label in enumerate(labels, 1))])}


# ---------------- numbers ----------------
_UNITS = {
    "en": dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
                   "fifteen sixteen seventeen eighteen nineteen".split(), range(20))),
    "sw": dict(zip("sifuri moja mbili tatu nne tano sita saba nane tisa".split(), range(10))),
}
_UNITS["sw"].update({prefix + stem: value for prefix in ("wa", "mi", "vi", "ma", "m")
                     for stem, value in (("wili", 2), ("tatu", 3), ("nne", 4), ("tano", 5), ("nane", 8))})
del _UNITS["sw"]["matatu"]  # usually means minibuses
_UNITS["sw"]["mmoja"] = 1
_UNITS["en"].update({"twice": 2, "thrice": 3})
_TENS = {
    "en": dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(), range(20, 100, 10))),
    "sw": dict(zip("kumi ishirini thelathini arobaini hamsini sitini sabini themanini tisini".split(),
                   range(10, 100, 10))),
}
_JOIN = {"en": r"[ -]", "sw": r" na "}
_SCALES = {"en": {"hundred": 100, "thousand": 1000, "million": 1_000_000},
           "sw": {"mia": 100, "elfu": 1000, "milioni": 1_000_000}}
_ONE = {"en": r"\bone\b", "sw": r"\b(?:moja|mmoja)\b"}


def digits(text: str) -> set:
    text = privacy.PLACEHOLDER.sub(" ", text)
    text = re.sub(r"(?m)^\s*\d{1,2}[.)]\s+", "", text)    # list numbering
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text)   # 1,000 -> 1000
    text = re.sub(r"(?<=\d):00\b", "", text)              # 15:00 -> 15
    return set(re.findall(r"(?:(?<![\w.-])[-\u2212])?\d+(?:\.\d+)?", text))  # keeps the sign of -5


def word_numbers(text: str, language: str) -> set:
    """Numbers written as words. A lone "one"/"moja" is skipped: it is rarely a quantity."""
    lang = "sw" if language == "sw" else "en"
    units, tens, found = _UNITS[lang], _TENS[lang], set()
    text = text.lower()
    ten_words, unit_words = "|".join(tens), "|".join(units)

    def compound(match):
        found.add(str(tens[match.group(1)] + units[match.group(2)]))
        return " "

    scales = _SCALES[lang]

    def scaled(match):
        first, second = match.group(1), match.group(2)
        scale, amount = (first, second) if lang == "sw" else (second, first)
        value = int(amount) if amount.isdigit() else tens.get(amount, units.get(amount, 1))
        found.add(str(value * scales[scale]))
        return " "

    amount = rf"(\d+|{ten_words}|{unit_words}|a)"
    scale_words = f"({'|'.join(scales)})"
    pattern = rf"\b{scale_words} {amount}\b" if lang == "sw" else rf"\b{amount} {scale_words}\b"
    text = re.sub(pattern, scaled, text)
    text = re.sub(rf"\b({ten_words}){_JOIN[lang]}({unit_words})\b", compound, text)
    for word in re.findall(r"[a-z]+", text):
        value = tens.get(word, units.get(word))
        if value is not None and value != 1:
            found.add(str(value))
    return found


def all_numbers(text: str, language: str) -> set:
    words = word_numbers(text, language)
    # In "2 thousand" the 2 is part of 2000, not a number of its own.
    scale = "|".join(_SCALES["sw" if language == "sw" else "en"])
    pattern = rf"\b(?:{scale}) \d+\b" if language == "sw" else rf"\b\d+ (?:{scale})\b"
    return digits(re.sub(pattern, " ", text, flags=re.I)) | words


def says_one(text: str, language: str) -> bool:
    return bool(re.search(_ONE["sw" if language == "sw" else "en"], text, re.I))


def clock_hours(text: str, source_language: str) -> set:
    """Kiswahili counts hours from 6 o'clock ("saa 11 jioni" is 5 pm), so a translation shifts them by 6."""
    pattern = (r"\bsaa (\d{1,2})\b" if source_language == "sw"
               else r"\b(\d{1,2})(?::\d\d ?(?:[ap]\.?m\b)?| ?(?:[ap]\.?m\b|o'clock))")
    return {int(h) for h in re.findall(pattern, text, re.I) if 1 <= int(h) <= 23}


# ---------------- warnings, names, language ----------------
_CAUTION = {
    "en": re.compile(r"\b(?:not|never|no|none|cannot|without|avoid|stop|warning|danger(?:ous)?|unless|"
                     r"prohibited|forbidden)\b|n[’']t\b", re.I),
    "sw": re.compile(r"\b(?:(?:usi|msi|wasi|asi|tusi|isi|visi|zisi)\w+e|hapana|hakuna|kamwe|si|sio|siyo|bila|"
                     r"marufuku|acha|epuka|onyo|hatari|tahadhari|(?:ha|hai|hu|hau|hawa|hatu|ham|si)fai|"
                     r"(?:ha|hai|hu|hau|hawa|hatu|ham|si)"
                     r"(?:paswi|ruhusiwi|takiwi|wezi))\b", re.I),
}


def caution_sentences(text: str, language: str) -> list:
    pattern = _CAUTION["sw" if language == "sw" else "en"]
    return [s for s in split_sentences(text) if pattern.search(s)]


_COMMON = {
    "en": set("the a an is are was were and or of to in on it this that with for you your be do not does they "
              "have has can will if from by at as more than".split()),
    "sw": set("ya wa na kwa ni katika la za cha kwamba hii hiyo au si kama pia lakini yake wake ili hadi "
              "zaidi baada kabla ikiwa".split()),
}


def wrong_language(answer: str, language: str) -> bool:
    words = re.findall(r"[a-z’']+", answer.lower())
    wanted = sum(w in _COMMON[language] for w in words)
    other = sum(w in _COMMON["sw" if language == "en" else "en"] for w in words)
    return len(words) >= 6 and other > wanted


def language_of(text: str, default: str = "en") -> str:
    """The passage may be in a different language from the one the reader chose for answers."""
    words = re.findall(r"[a-z’']+", text.lower())
    swahili = sum(w in _COMMON["sw"] or w in {"saa", "tarehe", "siku"} for w in words)
    english = sum(w in _COMMON["en"] for w in words)
    if swahili > english:
        return "sw"
    if english > swahili:
        return "en"
    # Nearly every Kiswahili word ends in a vowel; most English words do not.
    vowel_end = sum(w[-1] in "aeiou" for w in words) / max(len(words), 1)
    return "sw" if vowel_end >= 0.85 else "en" if vowel_end <= 0.6 else default


def new_names(answer: str, source: str) -> list:
    """Capitalised words in the middle of a sentence that the passage never mentions."""
    known = source.casefold()
    allowed = {"i", "ai", "english", "kiswahili", "swahili"}
    names = re.findall(r"(?:(?<=[a-z,;] )|(?<=Dr\. )|(?<=Mr\. )|(?<=Ms\. )|(?<=Mrs\. )|(?<=Prof\. ))"
                       r"[A-Z][A-Za-z’'-]{2,}", answer)
    return sorted({n for n in names if n.casefold() not in known and n.casefold() not in allowed})


def _plain(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def quote_in(quote: str, source: str) -> bool:
    quote = _plain(quote)
    whole = any(quote == _plain(sentence) for sentence in split_sentences(source))
    return bool(quote) and (whole or len(quote.split()) >= 3) and f" {quote} " in f" {_plain(source)} "


def _overlap(answer: str, source: str) -> float:
    stems = {w[:5] for w in re.findall(r"[^\W\d_]{4,}", source.casefold())}
    words = [w[:5] for w in re.findall(r"[^\W\d_]{4,}", answer.casefold())]
    return sum(w in stems for w in words) / len(words) if words else 1.0


def problems_in(reply: dict, task: str, source: str, language: str) -> list:
    """Return plain-English reasons to reject an answer. An empty list means it passed."""
    problems = []
    source_language = language_of(source, language)
    translated = source_language != language
    if task == "visual_outline":
        answer = "\n".join(step["label"] for step in reply["steps"])
        checked = f"{reply['title']}\n{answer}"
    else:
        answer = checked = reply["result"]

    if wrong_language(answer, language):
        problems.append(f"not written in {'Kiswahili' if language == 'sw' else 'English'}")
    if task == "define":  # a definition may rightly use words and numbers outside the passage
        return problems
    if task == "voice_question":
        if not reply["found_in_passage"]:
            return problems  # the app replaces this answer with its own fixed sentence
        if not reply["evidence"] or not all(quote_in(e, source) for e in reply["evidence"]):
            problems.append("the evidence is not copied exactly from the passage")

    source_numbers = all_numbers(source, source_language)
    answer_numbers = all_numbers(checked, language)
    if says_one(source, source_language):
        source_numbers = source_numbers | {"1"}
        answer_numbers = answer_numbers | ({"1"} if "1" not in answer_numbers else set())
    elif says_one(checked, language) and "1" in source_numbers:
        answer_numbers = answer_numbers | {"1"}
    if translated:  # accept a correctly shifted clock hour, and nothing else
        for hour in clock_hours(source, source_language):
            shifted = str((hour + 5) % 12 + 1)
            if shifted in answer_numbers:
                answer_numbers = (answer_numbers - {shifted}) | {str(hour)}
    added = answer_numbers - source_numbers
    if added:
        problems.append(f"numbers not in the passage: {', '.join(sorted(added))}")
    if task == "simplify":
        missing = source_numbers - answer_numbers
        if missing:
            problems.append(f"numbers missing: {', '.join(sorted(missing))}")
    if task in ("simplify", "summary"):
        before, after = caution_sentences(source, source_language), caution_sentences(answer, language)
        needed = (len(before) + 1) // 2 if task == "simplify" else min(len(before), 1)
        if len(after) < needed:
            problems.append("a warning or a 'not' from the passage seems to be missing")
    names = new_names(answer, source)
    # Names of places and bodies are often translated, so the second reviewer judges those.
    if not translated and (names and task != "explain" or len(names) > 1):
        problems.append(f"names not in the passage: {', '.join(names)}")
    size, original = len(answer.split()), len(source.split())
    if task == "simplify" and original >= 30 and size < original * 0.5:
        problems.append("much shorter than the passage, so information was probably dropped")
    if task == "summary" and len(split_sentences(answer)) > 8:
        problems.append("too long for a summary")
    if not translated and task != "voice_question" and size >= 12 and _overlap(answer, source) < 0.15:
        problems.append("does not seem to be about the passage")
    return problems
