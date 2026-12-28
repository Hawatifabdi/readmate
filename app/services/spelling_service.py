"""English spelling help: British and American spellings, and words spelled the way they sound."""
import re
from collections import defaultdict

from spellchecker import SpellChecker
from wordfreq import top_n_list, zipf_frequency

from app.messages import message

PUNCTUATION = ".,;:!?\"'()[]“”‘’"
NOTICE = "Suggestions may be imperfect. Check the word in context."
UNKNOWN = "This word is not in our word list. Names and new words may still be correct."
NOT_A_WORD = "Numbers are not checked."

# British ending or letters -> American, to find British words missing from the American dictionary.
BRITISH = [(r"our", "or"), (r"is(e|ed|es|er|ers|ing|ation|ations)$", r"iz\1"), (r"ys(e|ed|es|er|ing)$", r"yz\1"),
           (r"re(s|d)?$", r"er\1"), (r"ogue(s?)$", r"og\1"), (r"ll(ed|ing|er|ers)$", r"l\1"),
           (r"ence(s?)$", r"ense\1"), (r"amme(s?)$", r"am\1"), (r"ae|oe", "e")]
BRITISH_EXTRA = ("aeroplane aeroplanes cheque cheques enrol enrolment fulfil fulfilment instalment jewellery kerb "
                 "mould plough practise practised practising pyjamas sceptical skilful storey tyre tyres").split()

# Letters -> sound, applied in order. Vowels are dropped, because they cause most sound-based mistakes.
SOUNDS = [(re.compile(old), new) for old, new in (
    (r"^(kn|gn|pn)", "n"), (r"^wr", "r"), (r"^ps", "s"), (r"sch", "sk"), (r"tch", "ch"), (r"dge?", "j"),
    (r"dn", "n"), (r"ph", "f"), (r"gh(?=t|$)", ""), (r"wh", "w"), (r"[ts]ion", "shn"), (r"sc(?=[eiy])", "s"),
    (r"c(?=[eiy])", "s"), (r"c(?!h)|q", "k"), (r"x", "ks"), (r"z", "s"), (r"(?<=[aeiou])[wh]", ""),
    (r"(?<=[aeiou])r(?=[^aeiouy])", ""), (r"^[aeiou]+", "A"), (r"[aeiouy]", ""), (r"(.)\1+", r"\1"))]


def _load():
    spell = SpellChecker()  # English only: pyspellchecker ships no Swahili dictionary
    common = [w for w in top_n_list("en", 50000) if w.isalpha() and w.isascii()]
    british = [w for w in common if w not in spell and zipf_frequency(w, "en") >= 2.8
               and any(re.sub(old, new, w) != w and re.sub(old, new, w) in spell for old, new in BRITISH)]
    spell.word_frequency.load_words(british + BRITISH_EXTRA)
    by_sound = defaultdict(list)
    for word in common[:20000]:  # everyday words only, which also keeps the app quick to start
        if word in spell and len(word) > 1:
            by_sound[_sound(word)].append(word)
    return spell, by_sound, set(british + BRITISH_EXTRA)


def _sound(word: str) -> str:
    """A rough key for how a word sounds: 'skool' and 'school' both give 'skl'."""
    key = word.lower()
    for old, new in SOUNDS:
        key = old.sub(new, key)
    return key


def _distance(a: str, b: str) -> int:
    """How many letters must be added, removed or changed to turn a into b."""
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            previous, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, previous + (x != y))
    return row[-1]


def _suggest(word: str) -> list:
    alike = set(_by_sound.get(_sound(word), ()))
    # Looking two letters away is slow for long words, so do it only when it is needed and quick.
    one_away = alike or len(word) > 16
    near = _spell.known(_spell.edit_distance_1(word)) if one_away else (_spell.candidates(word) or set())

    def score(option):  # common words that sound the same and look similar come first
        return (zipf_frequency(option, "en") + 1.5 * (option in alike) + (option in _british)
                - _distance(word, option))
    scores = {option: score(option) for option in (alike | set(near)) - {word}}
    # Leave out far-fetched options: a long list of similar words is hard to choose from.
    good = [option for option in scores if scores[option] >= max(scores.values()) - 3]
    return sorted(good, key=lambda option: (-scores[option], option))[:5]


_spell, _by_sound, _british = _load()


def suggest_spelling(word: str, language: str = "en") -> dict:
    """Return dictionary-based suggestions; this is assistance, not a guarantee."""
    cleaned = word.strip().strip(PUNCTUATION)
    if not cleaned or len(cleaned.split()) != 1:
        raise ValueError(message("one_word", language))
    if language == "sw":
        return {"word": cleaned, "is_correct": None, "suggestions": [],
                "notice": "Ukaguzi wa tahajia wa Kiswahili bado haupatikani. Unaweza kusikia neno likitamkwa."}
    plain = cleaned.lower().replace("’", "'")
    if not re.search(r"[^\W\d_]", plain):
        return {"word": cleaned, "is_correct": None, "suggestions": [], "notice": NOT_A_WORD}
    if all(part in _spell for part in plain.split("-")):  # "well-known" is two known words
        return {"word": cleaned, "is_correct": True, "suggestions": [], "notice": NOTICE}
    suggestions = _suggest(plain)
    return {"word": cleaned, "is_correct": False, "suggestions": suggestions,
            "notice": NOTICE if suggestions else UNKNOWN}
