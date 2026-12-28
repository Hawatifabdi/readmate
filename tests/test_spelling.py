"""Spelling help: British words, words spelled by sound, and the way results are shown."""
import time

import pytest

from app.services.spelling_service import suggest_spelling


@pytest.mark.parametrize("word", ["colour", "organise", "programme", "centre", "travelled", "practise", "cheque",
                                  "color", "organize", "don't", "don’t", "well-known", "Nairobi", "“glucose,”"])
def test_correct_words_are_accepted(word):
    assert suggest_spelling(word)["is_correct"] is True


@pytest.mark.parametrize("typed,meant", [("skool", "school"), ("foto", "photo"), ("nolej", "knowledge"),
                                         ("sed", "said"), ("wich", "which"), ("becuase", "because"),
                                         ("wensday", "wednesday"), ("colur", "colour")])
def test_likely_word_comes_first(typed, meant):
    result = suggest_spelling(typed)
    assert result["is_correct"] is False and result["suggestions"][0] == meant


@pytest.mark.parametrize("typed", ["alot", "sence", "definately", "recieve", "enviroment"])
def test_common_mistakes_are_not_accepted(typed):
    assert suggest_spelling(typed)["is_correct"] is False


def test_numbers_are_not_called_wrong():
    assert suggest_spelling("1963")["is_correct"] is None


def test_unknown_word_is_explained():
    result = suggest_spelling("qzxqzxqzxqzx")
    assert result["suggestions"] == [] and "Names" in result["notice"]


def test_long_input_is_quick():
    start = time.perf_counter()
    suggest_spelling("a" * 30 + "bcdefgh")
    assert time.perf_counter() - start < 2
