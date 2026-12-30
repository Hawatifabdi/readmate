"""AI help through Google's Gemini API, with a mock mode that needs no key.

17. Workflow orchestration. One request goes through these steps:
validate and clean -> safety screen -> cache -> hide contact details -> choose context
-> model (with retries and a backup model) -> format check -> rule checks
-> second-model review -> one repair attempt -> safe fallback -> log.

The passage and question are never logged.
"""
import os
import time

from app.ai import (cache, checks, config, context, fallback, monitoring, privacy, prompts, provider, review,
                    safety, text_input, tools)
from app.ai.errors import AIError
from app.messages import message

MAX_PASSAGE_CHARS, MAX_QUESTION_CHARS = config.MAX_PASSAGE_CHARS, config.MAX_QUESTION_CHARS
# Problems that a safe fallback may hide. Wrong setup or too much input must be shown.
_RECOVERABLE = {"ai_failed", "ai_timeout", "ai_limit", "ai_budget", "ai_bad_reply"}


def _mock(task: str, language: str) -> dict:
    text = ("[MFANO] Hili ni jibu la majaribio. Huduma ya AI bado haijaunganishwa." if language == "sw"
            else "[MOCK] This is a test answer. No AI provider is connected yet.")
    result = {"task": task, "result": text, "language": language, "mock": True}
    if task == "voice_question":
        result["found_in_passage"] = False
    if task == "visual_outline":
        result.update(title=text, steps=[])
    return result


def _fixed_reply(task: str, language: str, key: str) -> dict:
    reply = {"task": task, "language": language, "result": message(key, language), "guardrail": key}
    if task == "voice_question":
        reply["found_in_passage"] = False
    if task == "visual_outline":
        reply.update(title=reply["result"], steps=[])
    return reply


def _ask_model(job: dict, feedback: list) -> tuple:
    """One answer from the model, parsed into the agreed format."""
    task, language, api_key, deadline = job["task"], job["language"], job["key"], job["deadline"]
    models = [config.model(), config.fallback_model()]
    note = context.lookup_glossary(job["question"], language) if task == "define" else ""
    prompt = prompts.task_prompt(job["context"], task, job["question"], job["history"], note, feedback)
    if task == "define" and config.switch("AI_TOOLS") and not job["injection"]:
        try:
            payload = provider.build_payload(prompt, task, language, models[0], tools.DECLARATIONS)
            parts, model = tools.generate(payload, models, api_key, deadline, job["passage"], language)
            return checks.parse_reply(provider.text_of(parts), task, language), model
        except AIError as exc:
            if exc.key not in ("ai_setup", "ai_bad_reply"):
                raise
    payload = provider.build_payload(prompt, task, language, models[0])
    body, model = provider.generate(payload, models, api_key, deadline)
    return checks.parse_reply(provider.text_of(provider.parts_of(body)), task, language), model


def _second_opinion(job: dict, reply: dict) -> tuple:
    """Ask another model to fact-check. Returns ('passed' | 'failed' | 'skipped', problems)."""
    task = job["task"]
    if not config.switch("AI_VERIFY") or task == "define" or reply.get("found_in_passage") is False:
        return "skipped", []
    prompt = prompts.verify_prompt(job["passage"], task, reply["result"], job["question"])
    try:
        model = config.verify_model()
        payload = provider.build_payload(prompt, "verify", job["language"], model)
        body, _ = provider.generate(payload, [model, config.model()], job["key"], job["deadline"])
        data = checks.parse_json(provider.text_of(provider.parts_of(body)))
        if not isinstance(data.get("supported"), bool):
            raise AIError("ai_bad_reply")
    except AIError:
        return "skipped", []
    if data["supported"]:
        return "passed", []
    problems = data.get("problems") if isinstance(data.get("problems"), list) else []
    return "failed", [str(p)[:200] for p in problems[:5]] or ["the reviewer found unsupported content"]


def _checked_answer(job: dict, facts: dict) -> dict:
    """Generate, check, and allow one repair before giving up."""
    feedback = []
    for attempt in (1, 2):
        try:
            reply, facts["model"] = _ask_model(job, feedback)
        except AIError as exc:
            if exc.key != "ai_bad_reply" or attempt == 2:
                raise
            feedback = ["the reply was not complete, valid JSON in the required shape"]
            continue
        problems = checks.problems_in(reply, job["task"], job["passage"], job["language"])
        problems += safety.output_problems(reply["result"], job["passage"], prompts.CANARY)
        # Only fixed reason names are recorded: the reviewer's own words could repeat the passage.
        codes = [p.split(":")[0] for p in problems]
        verdict = "skipped"
        if not problems:
            verdict, problems = _second_opinion(job, reply)
            codes = ["ai_reviewer"] if problems else []
        if not problems:
            if reply.get("found_in_passage") is False:  # never show unchecked claims beside "not found"
                reply.update(result=message("not_in_passage", job["language"]), evidence=[])
            reply["checks"] = {"rules": "passed", "ai_reviewer": verdict}
            return reply
        monitoring.count("rejected_answers")
        feedback = problems
        facts["rejected"] = codes
    raise AIError("ai_bad_reply")


def assist_text(text: str, task: str, question: str = "", language: str = "en", history=None) -> dict:
    """AI_PROVIDER=mock needs no key; AI_PROVIDER=gemini needs AI_API_KEY in .env."""
    started, language = time.monotonic(), "sw" if language == "sw" else "en"
    facts = {"task": task, "language": language, "model": ""}
    outcome = "error"
    try:
        question = question if task in ("voice_question", "define") else ""
        text, question = text_input.validate(text, task, question)

        concern = safety.screen_question(question) if question else ""
        if concern in ("crisis", "diagnosis"):
            outcome = "guardrail"
            return _fixed_reply(task, language, concern)
        if concern:
            raise AIError("ai_blocked", 400)

        chosen = os.getenv("AI_PROVIDER", "").strip().lower()
        if chosen == "mock":
            outcome = "mock"
            return _mock(task, language)
        api_key = os.getenv("AI_API_KEY", "").strip()
        if chosen != "gemini" or not api_key:
            raise AIError("ai_not_ready", 501)

        turns = text_input.history(history) if task == "voice_question" else []
        turns = [t for t in turns if not safety.screen_question(t["question"]) and not safety.has_injection(t["answer"])]
        cache_key = cache.key(config.PROMPT_VERSION, config.model(), config.switch("AI_VERIFY"),
                              task, language, text, question, turns)
        if config.switch("AI_CACHE") and (hit := cache.get(cache_key)):
            outcome = "cache_hit"
            facts["model"] = hit.pop("_model", "")
            hit["answer_id"] = review.remember(dict(facts))
            return {**hit, "cached": True}

        redactor = privacy.Redactor()
        passage, safe_question = redactor.hide(text), redactor.hide(question)
        turns = [{k: redactor.hide(v) for k, v in t.items()} for t in turns]
        selected, shortened = context.select(passage, task, safe_question, turns)
        job = {"task": task, "language": language, "question": safe_question, "history": turns,
               "passage": passage, "context": selected, "key": api_key,
               "injection": safety.has_injection(text), "deadline": started + config.TOTAL_DEADLINE}
        try:
            reply = _checked_answer(job, facts)
            outcome = "ok"
        except AIError as exc:
            facts["error"] = exc.key
            reply = None
            if exc.key in _RECOVERABLE and config.switch("AI_FALLBACK"):
                reply = fallback.reply_for(task, passage, safe_question, language)
            if reply is None:
                raise
            outcome = "fallback"
            reply["reason"] = exc.key
            review.append("feedback.jsonl", {"kind": "auto_flag", **facts})

        reply = redactor.restore(reply)
        if job["injection"]:
            reply["warning"] = message("injection_warning", language)
        if shortened and not reply.get("fallback"):
            reply["context"] = "selected_sentences"
        if outcome == "ok" and config.switch("AI_CACHE"):
            cache.put(cache_key, {**reply, "_model": facts["model"]})
        reply["answer_id"] = review.remember(dict(facts))
        return reply
    except AIError as exc:
        facts["error"] = exc.key
        raise
    finally:
        monitoring.event(outcome=outcome, ms=int((time.monotonic() - started) * 1000), **facts)
