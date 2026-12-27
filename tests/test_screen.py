"""Checks on the page itself: translations are complete, and every script and element exists."""
import re
from pathlib import Path

import pytest

from app import create_app

STATIC = Path(__file__).parent.parent / "app" / "static"
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
SCRIPTS = {p.name: p.read_text(encoding="utf-8") for p in STATIC.glob("*.js")}


def strings(language):
    """Key -> text for one language in i18n.js."""
    english, swahili = re.split(r"^  sw: \{", SCRIPTS["i18n.js"], flags=re.M)
    block = english if language == "en" else swahili
    return dict(re.findall(r"(\w+): '([^']*)'", block))


@pytest.fixture
def client():
    return create_app().test_client()


def test_both_languages_have_the_same_keys():
    assert strings("en").keys() == strings("sw").keys()


def test_every_text_key_used_is_translated():
    used = set(re.findall(r'data-i18n(?:-placeholder|-label)?="(\w+)"', HTML))
    for code in SCRIPTS.values():
        used |= set(re.findall(r"\bt\('(\w+)'", code))
    used |= {"helpful", "notHelpful", "feedbackSaved", "feedbackNotSaved", "definitionTest", "definitionByAI"}
    assert used <= strings("en").keys()


def test_placeholders_match_in_both_languages():
    english, swahili = strings("en"), strings("sw")
    for key, text in english.items():
        assert set(re.findall(r"\{\w+\}", text)) == set(re.findall(r"\{\w+\}", swahili[key])), key


def test_scripts_are_served_and_their_elements_exist(client):
    loaded = re.findall(r'<script src="/static/([\w.]+)"', HTML)
    assert {"definitions.js", "feedback.js"} <= set(loaded)
    ids = set(re.findall(r'\bid="(\w+)"', HTML))
    for name in loaded:
        assert client.get(f"/static/{name}").status_code == 200
        assert set(re.findall(r"\$\('(\w+)'\)", SCRIPTS[name])) <= ids, name


@pytest.mark.parametrize("language,mark", [("en", "[MOCK]"), ("sw", "[MFANO]")])
def test_define_reply_has_what_the_panel_needs(client, monkeypatch, language, mark):
    monkeypatch.setenv("AI_PROVIDER", "mock")
    body = {"text": "Plants make glucose.", "task": "define", "question": "glucose", "language": language}
    reply = client.post("/api/assist", json=body).json
    assert reply["mock"] is True and reply["result"].startswith(mark)


@pytest.mark.parametrize("language", ["en", "sw"])
def test_define_without_a_word_is_refused(client, language):
    body = {"text": "Plants make glucose.", "task": "define", "question": "  ", "language": language}
    assert client.post("/api/assist", json=body).status_code == 400
