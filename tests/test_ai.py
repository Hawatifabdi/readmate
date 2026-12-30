"""AI tests use a fake provider: no key, no internet, no cost."""
import io
import json
import urllib.error

import pytest

from app import create_app
from app.ai import checks, provider, review
from app.ai.errors import AIError

PASSAGE = "Do not take more than 2 tablets in 24 hours. Dr. Otieno said this on 4 May."
FAITHFUL = "Do not take more than 2 tablets in 24 hours. Dr. Otieno said this on 4 May."
SWAHILI = "Usinywe zaidi ya vidonge 2 kwa saa 24. Dr. Otieno alisema hivi tarehe 4 May."


@pytest.fixture
def client():
    return create_app().test_client()


def body(reply, finish="STOP"):
    text = reply if isinstance(reply, str) else json.dumps(reply)
    return {"candidates": [{"finishReason": finish, "content": {"parts": [{"text": text}]}}],
            "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20}}


@pytest.fixture
def fake(monkeypatch):
    """Use the real pipeline, but replace the network. Replies are used in order; the last one repeats."""
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "test-key")
    monkeypatch.setenv("AI_MODEL", "gemini-3.8-flash")
    monkeypatch.setenv("AI_VERIFY", "off")
    monkeypatch.setenv("AI_FALLBACK", "off")
    monkeypatch.setenv("AI_TOOLS", "off")
    calls = []

    def use(*replies):
        def send(payload, model, api_key, timeout):
            calls.append({"payload": payload, "model": model})
            reply = replies[min(len(calls), len(replies)) - 1]
            if isinstance(reply, Exception):
                raise reply
            return reply if isinstance(reply, dict) and "candidates" in reply else body(reply)
        monkeypatch.setattr(provider, "send", send)
        return calls

    return use


def ask(client, **request):
    return client.post("/api/assist", json={"text": PASSAGE, **request})


def prompt_of(call):
    return call["payload"]["contents"][0]["parts"][0]["text"]


# ---- the agreed formats ----
@pytest.mark.parametrize("task", ["simplify", "explain", "summary"])
def test_text_tasks(client, fake, task):
    calls = fake({"result": SWAHILI})
    data = ask(client, task=task, language="sw").json
    assert data["result"] == SWAHILI and data["task"] == task and data["language"] == "sw"
    assert data["checks"] == {"rules": "passed", "ai_reviewer": "skipped"} and data["answer_id"]
    assert "Reply in Kiswahili" in calls[0]["payload"]["systemInstruction"]["parts"][0]["text"]
    assert calls[0]["payload"]["generationConfig"]["responseFormat"]["text"]["schema"]["required"] == ["result"]


def test_voice_question_needs_real_evidence(client, fake):
    fake({"result": "At most 2 tablets.", "found_in_passage": True,
          "evidence": ["Do not take more than 2 tablets in 24 hours."]})
    data = ask(client, task="voice_question", question="How many tablets?").json
    assert data["found_in_passage"] is True and data["evidence"]


def test_made_up_evidence_is_rejected(client, fake):
    calls = fake({"result": "At most 2.", "found_in_passage": True, "evidence": ["Take 2 with food."]})
    assert ask(client, task="voice_question", question="How many?").status_code == 502
    assert len(calls) == 2 and "rejected" in prompt_of(calls[1])  # one repair attempt


def test_visual_outline(client, fake):
    fake('```json\n{"title": "Tablets", "steps": ["Take at most 2 tablets", "Count over 24 hours"]}\n```')
    data = ask(client, task="visual_outline").json
    assert data["steps"][1] == {"id": 2, "label": "Count over 24 hours"}
    assert data["result"] == "Tablets\n1. Take at most 2 tablets\n2. Count over 24 hours"


def test_define(client, fake):
    calls = fake({"result": "A small solid piece of medicine."})
    assert ask(client, task="define", question="tablets").status_code == 200
    assert 'Word: "tablets"' in prompt_of(calls[0])
    assert ask(client, task="define").status_code == 400


@pytest.mark.parametrize("task,reply", [
    ("simplify", "not json"),
    ("simplify", []),
    ("simplify", {"result": "  "}),
    ("voice_question", {"result": "Yes", "found_in_passage": "yes"}),
    ("visual_outline", {"title": "T", "steps": []}),
    ("visual_outline", {"steps": ["a"]}),
])
def test_bad_replies_are_rejected(client, fake, task, reply):
    fake(reply)
    response = ask(client, task=task, question="Why?")
    assert response.status_code == 502 and "reply" in response.json["error"]


# ---- accuracy ----
@pytest.mark.parametrize("task,answer,reason", [
    ("simplify", "Do not take more than 3 tablets in 24 hours. Dr. Otieno said this on 4 May.", "numbers not in"),
    ("simplify", "Do not take more than 2 tablets in a day. Dr. Otieno said this on 4 May.", "numbers missing"),
    ("simplify", "Take 2 tablets in 24 hours. Dr. Otieno said this on 4 May.", "warning"),
    ("summary", "Do not take more than 2 tablets, said Dr. Kamau.", "names not in"),
    ("summary", "Usinywe zaidi ya vidonge 2 kwa saa 24 na Dr. Otieno alisema hivi.", "not written in English"),
])
def test_rules_catch_unfaithful_answers(task, answer, reason):
    problems = checks.problems_in({"result": answer}, task, PASSAGE, "en")
    assert any(reason in p for p in problems), problems


def test_numbers_written_as_words_are_understood():
    assert checks.all_numbers("twenty-four hours, two tablets, one of them", "en") == {"24", "2"}
    assert checks.all_numbers("watoto kumi na mbili, vidonge viwili", "sw") == {"12", "2"}
    assert checks.all_numbers("1,000 people", "en") == {"1000"}


def test_second_model_can_reject_and_repair(client, fake, monkeypatch):
    monkeypatch.setenv("AI_VERIFY", "on")
    calls = fake({"result": FAITHFUL}, {"supported": False, "problems": ["changed meaning"]},
                 {"result": FAITHFUL}, {"supported": True, "problems": []})
    data = ask(client, task="summary").json
    assert data["checks"]["ai_reviewer"] == "passed" and len(calls) == 4
    assert calls[1]["model"] == "gemini-3.5-flash-lite" and "changed meaning" in prompt_of(calls[2])


def test_fallback_uses_only_the_readers_words(client, fake, monkeypatch):
    monkeypatch.setenv("AI_FALLBACK", "on")
    fake({"result": "Take 9 tablets."})
    data = ask(client, task="summary").json
    assert data["fallback"] and "Do not take more than 2 tablets" in data["result"] and "9" not in data["result"]
    assert review.read("feedback.jsonl")[0]["kind"] == "auto_flag"
    assert "Otieno" not in json.dumps(review.read("feedback.jsonl"))


# ---- failures, retries, limits ----
def test_missing_key(client, monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "")
    response = ask(client, language="sw")
    assert response.status_code == 501 and "haijaunganishwa" in response.json["error"]


def test_too_long_and_unreadable(client, fake):
    fake({"result": "x"})
    assert client.post("/api/assist", json={"text": "a" * 20_001}).status_code == 413
    assert client.post("/api/assist", json={"text": "12345 !!!"}).status_code == 400


def test_temporary_errors_are_retried(client, fake):
    calls = fake(AIError("ai_failed", 502, 503), {"result": FAITHFUL})
    assert ask(client, task="summary").status_code == 200 and len(calls) == 2


def test_usage_limit_switches_to_backup_model(client, fake):
    calls = fake(AIError("ai_limit", 429, 429), {"result": FAITHFUL})
    assert ask(client, task="summary").status_code == 200
    assert [c["model"] for c in calls] == ["gemini-3.8-flash", "gemini-3.5-flash-lite"]


def test_schema_rejected_then_plain_json(client, fake):
    calls = fake(AIError("ai_setup", 502, 400), {"result": FAITHFUL})
    assert ask(client, task="summary").status_code == 200
    assert calls[1]["payload"]["generationConfig"]["responseMimeType"] == "application/json"


@pytest.mark.parametrize("problem,status", [
    (urllib.error.HTTPError("u", 429, "", {}, io.BytesIO()), 429),
    (urllib.error.HTTPError("u", 403, "", {}, io.BytesIO()), 502),
    (urllib.error.HTTPError("u", 500, "", {}, io.BytesIO()), 502),
    (urllib.error.URLError(TimeoutError()), 504),
    (TimeoutError(), 504),
    (urllib.error.URLError("no internet"), 502),
])
def test_provider_failures(client, monkeypatch, caplog, problem, status):
    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.setenv("AI_API_KEY", "secret-key")
    monkeypatch.setenv("AI_FALLBACK", "off")

    def fail(*_args, **_kwargs):
        raise problem

    monkeypatch.setattr(provider.urllib.request, "urlopen", fail)
    response = ask(client)
    assert response.status_code == status and response.json["error"]
    assert "secret-key" not in response.get_data(as_text=True) + caplog.text
    assert "Otieno" not in caplog.text


@pytest.mark.parametrize("finish,error", [("STOP", None), ("MAX_TOKENS", "ai_bad_reply"), ("SAFETY", "ai_blocked")])
def test_reading_the_provider_response(finish, error):
    reply = {"candidates": [{"finishReason": finish, "content": {"parts": [
        {"text": "thinking", "thought": True}, {"text": '{"result": "a"}'}]}}]}
    if error is None:
        assert provider.text_of(provider.parts_of(reply)) == '{"result": "a"}'
    else:
        with pytest.raises(AIError) as caught:
            provider.parts_of(reply)
        assert caught.value.key == error


def test_key_goes_in_a_header(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen.update(url=request.full_url, key=request.get_header("X-goog-api-key"))
        return io.BytesIO(b"{}")

    monkeypatch.setattr(provider.urllib.request, "urlopen", urlopen)
    provider.send({}, "m", "secret", 5)
    assert seen["key"] == "secret" and "secret" not in seen["url"]


def test_english_passage_answered_in_kiswahili_is_checked_fairly():
    assert checks.problems_in({"result": SWAHILI}, "summary", PASSAGE, "sw") == []
    changed = SWAHILI.replace("vidonge 2", "vidonge 5")
    assert any("numbers" in p for p in checks.problems_in({"result": changed}, "summary", PASSAGE, "sw"))


def test_kiswahili_clock_time_translates_correctly():
    source = "Maktaba itafungwa saa 11 jioni Ijumaa."
    assert checks.problems_in({"result": "The library closes at 5 pm on Friday."}, "summary", source, "en") == []
    assert checks.problems_in({"result": "The library closes at 7 pm on Friday."}, "summary", source, "en")


# ---- problems found in review ----
def test_reviewer_wording_never_reaches_logs(client, fake, monkeypatch, caplog):
    monkeypatch.setenv("AI_VERIFY", "on")
    monkeypatch.setenv("AI_FALLBACK", "on")
    fake({"result": FAITHFUL}, {"supported": False, "problems": ["Otieno secret"]},
         {"result": FAITHFUL}, {"supported": False, "problems": ["Otieno secret"]})
    ask(client, task="summary")
    assert "secret" not in caplog.text + json.dumps(review.read("feedback.jsonl"))


def test_not_found_answer_has_no_extra_claims(client, fake):
    fake({"result": "Dr. Otieno will help you.", "found_in_passage": False, "evidence": []})
    assert ask(client, task="voice_question", question="Price?").json["result"] == "The passage does not say."


def test_short_kiswahili_warning_cannot_be_reversed():
    assert checks.problems_in({"result": "Watoto wale dawa. Kunywa maji safi."}, "simplify",
                              "Kunywa maji safi. Watoto wasile dawa.", "sw")


@pytest.mark.parametrize("source,answer,language", [
    ("Take one tablet daily with the food.", "Take 1 tablet daily with the food.", "en"),
    ("Take 1 tablet daily with the food.", "Take one tablet daily with the food.", "en"),
    ("The fee is one hundred shillings for the class.", "The fee is 100 shillings for the class.", "en"),
    ("There are 2,000 students in the school.", "There are two thousand students in the school.", "en"),
    ("Brush your teeth twice a day.", "Brush your teeth 2 times a day.", "en"),
    ("Ada ni shilingi mia tano kwa darasa.", "Ada ni shilingi 500 kwa darasa.", "sw"),
    ("Kunywa vidonge vinne kwa siku.", "Kunywa vidonge 4 kwa siku.", "sw"),
    ("Kuna watu elfu mbili katika kijiji.", "Kuna watu 2000 katika kijiji.", "sw"),
    ("The office closes at 15:00 on Friday.", "Ofisi hufungwa saa 9 alasiri siku ya Ijumaa.", "sw"),
    ("Usitumie dawa hii ukiwa na mimba.", "Dawa hii haifai kwa wanawake wenye mimba.", "sw"),
])
def test_same_number_written_differently_is_accepted(source, answer, language):
    assert checks.problems_in({"result": answer}, "simplify", source, language) == []


def test_lost_minus_sign_and_one_word_evidence_are_rejected():
    assert checks.problems_in({"result": "Keep it below 5 degrees."}, "summary", "Keep it below -5 degrees.", "en")
    assert not checks.quote_in("The", "The office is closed on Sunday.")
