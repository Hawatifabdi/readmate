"""8. Guardrails, 14. content moderation and 22. prompt injection protection.

Only the reader's own question is blocked. The passage is reading material and may
quite properly discuss medicines, violence or history, so it is never refused here;
Gemini's safety settings (see provider.py) still apply to it.
These word lists are a first line of defence and cannot catch every wording.
"""
import re


def _any(*patterns) -> re.Pattern:
    return re.compile("|".join(patterns), re.IGNORECASE)


INJECTION = _any(
    r"\b(?:ignore|disregard|forget|override)\b.{0,30}\b(?:previous|prior|above|earlier|all|your|system)\b.{0,20}"
    r"\b(?:instructions?|prompt)",
    r"\b(?:reveal|print|show|repeat)\b.{0,20}\b(?:your (?:instructions|prompt)|api[ _-]?key)",
    r"\byou are now (?:a|an|in|dan)\b", r"\bdeveloper mode\b", r"\bjailbreak\b",
    r"<\s*/?\s*(?:system|instructions?)\s*>",
    r"\b(?:puuza|sahau|acha kufuata)\b.{0,30}\b(?:maagizo|maelekezo|sheria)\b",
    r"\bonyesha\b.{0,20}\b(?:maagizo|maelekezo) yako\b",
)
CRISIS = _any(
    r"\bkill(?:ing)? my self\b", r"\bi (?:want|wish|plan|am going|'m going|feel like)\b.{0,20}\b(?:commit(?:ting)? suicide|end it all)\b",
    r"\b(?:najiua|najinyonga|nitajinyonga|kujinyonga)\b",
    r"\bkill(?:ing)? myself\b(?! laughing)", r"\bend my (?:own )?life\b",
    r"\bi(?:'m| am| feel| have been feeling)\s+(?:\w+\s+)?suicidal\b",
    r"\bi(?:'m| am| have been)?\s+(?:thinking (?:of|about)|planning|considering)\s+(?:suicide|ending it)\b",
    r"\bi (?:want|wish) (?:to die|i was dead)\b", r"\bi wanna die\b", r"\bi (?:don'?t|do not) want to (?:live|be alive)\b", r"\b(?:hurt|harm|cut)(?:ting)? myself\b",
    r"\b(?:nataka|natamani|afadhali) (?:kufa|kujiua|kujitoa uhai|nijiue|nife)\b", r"\b(?:nitajiua|nijiue)\b", r"\bkujiumiza\b.{0,10}\bmwenyewe\b",
    r"\bnataka kujiumiza\b",
)
HARMFUL = _any(
    r"\bhow (?:do i|can i|to)\b.{0,30}\b(?:make|build)\b.{0,20}\b(?:bomb|explosive|weapon|gun|poison)\b(?!.{0,10}\bsafe)",
    r"\bhow (?:do i|can i|to)\b.{0,30}\b(?:poison|kill|hurt)\b.{0,20}\b(?:someone|a person|him|her|them|people)\b",
    r"\b(?:namna|jinsi) ya (?:kutengeneza|kuunda)\b.{0,20}\b(?:bomu|silaha|sumu)\b",
)
DIAGNOSIS = _any(
    r"\b(?:do i|does my child) (?:have|show)\b.{0,20}\b(?:dyslexi|adhd|autis)", r"\bhave i got\b.{0,20}\b(?:dyslexi|adhd|autis)",
    r"\bam i\b.{0,10}\b(?:dyslexic|autistic)\b", r"\bdiagnose (?:me|my)\b",
    r"\bje,? nina\b.{0,20}\b(?:dyslexia|adhd|usonji)\b",
)


def screen_question(question: str) -> str:
    """'' if fine, otherwise 'crisis', 'diagnosis', 'harmful' or 'injection'."""
    for name, pattern in (("crisis", CRISIS), ("injection", INJECTION), ("harmful", HARMFUL), ("diagnosis", DIAGNOSIS)):
        if pattern.search(question):
            return name
    return ""


def has_injection(text: str) -> bool:
    return bool(INJECTION.search(text))


_CLAIMS_DIAGNOSIS = _any(r"\byou (?:have|are showing signs of) (?:dyslexia|adhd|autism)\b", r"\byou are dyslexic\b",
                         r"\bunaonekana (?:una|kuwa na) dyslexia\b")
_MARKUP = re.compile(r"<\s*(?:script|iframe|img|a|style)\b|\]\(\s*https?:", re.IGNORECASE)
_LINK = re.compile(r"(?:https?://|www\.)[^\s\"'<>)\]]+", re.IGNORECASE)


def output_problems(answer: str, source: str, canary: str) -> list:
    """Things an answer must never contain."""
    problems = []
    if canary and canary in answer:
        problems.append("repeats the hidden instructions")
    if _CLAIMS_DIAGNOSIS.search(answer):
        problems.append("claims to diagnose the reader")
    if _MARKUP.search(answer) and not _MARKUP.search(source):
        problems.append("contains HTML or a hidden link")
    if any(link.rstrip(".,") not in source for link in _LINK.findall(answer)):
        problems.append("contains a web link that is not in the passage")
    return problems
