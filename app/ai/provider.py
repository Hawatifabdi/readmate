"""11. Error handling, 12. retries, the model half of 10. fallbacks, and Gemini's own safety filter.

The key is sent only in a request header. Nothing here logs the passage.
"""
import json
import random
import socket
import threading
import time
import urllib.error
import urllib.request

from app.ai import config, limits, monitoring, prompts
from app.ai.errors import AIError

API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRY_CODES = {500, 502, 503, 504}
MAX_ATTEMPTS = 3
sleep = time.sleep  # tests replace this

SAFETY_SETTINGS = [{"category": f"HARM_CATEGORY_{name}", "threshold": level} for name, level in (
    ("HARASSMENT", "BLOCK_MEDIUM_AND_ABOVE"), ("HATE_SPEECH", "BLOCK_MEDIUM_AND_ABOVE"),
    ("SEXUALLY_EXPLICIT", "BLOCK_MEDIUM_AND_ABOVE"), ("DANGEROUS_CONTENT", "BLOCK_ONLY_HIGH"))]
# Room for the answer and the model's thinking, which counts towards the same limit.
MAX_OUTPUT_TOKENS = {"simplify": 16_000, "explain": 8_000, "summary": 4_000, "visual_outline": 4_000,
                     "voice_question": 4_000, "define": 2_000, "verify": 4_000}


class Breaker:
    """Stop calling a model for a while after it has failed several times in a row."""
    LIMIT, COOL_DOWN = 5, 60

    def __init__(self):
        self.lock = threading.Lock()
        self.reset()

    def reset(self):
        self.failures, self.open_until = {}, {}

    def allow(self, model):
        return time.monotonic() >= self.open_until.get(model, 0)

    def record(self, model, ok):
        with self.lock:
            self.failures[model] = 0 if ok else self.failures.get(model, 0) + 1
            if self.failures[model] >= self.LIMIT:
                self.open_until[model] = time.monotonic() + self.COOL_DOWN


breaker = Breaker()


def build_payload(prompt: str, kind: str, language: str, model: str, tools: list = None) -> dict:
    generation = {
        "responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": prompts.SCHEMAS[kind]}},
        "maxOutputTokens": MAX_OUTPUT_TOKENS[kind],
    }
    if model.startswith("gemini-3"):
        generation["thinkingConfig"] = {"thinkingLevel": "medium" if kind == "verify" else "low"}
    payload = {
        "systemInstruction": {"parts": [{"text": prompts.instructions(language)}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": generation,
        "safetySettings": SAFETY_SETTINGS,
    }
    if tools:
        payload["tools"] = [{"functionDeclarations": tools}]
    return payload


def _without_schema(payload: dict) -> dict:
    generation = {k: v for k, v in payload["generationConfig"].items() if k != "responseFormat"}
    generation["responseMimeType"] = "application/json"
    return {**payload, "generationConfig": generation}


def send(payload: dict, model: str, api_key: str, timeout: float) -> dict:
    """One HTTP request. Tests replace urlopen or this function."""
    request = urllib.request.Request(
        API_URL.format(model=model),
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise AIError("ai_limit", 429, 429) from None
        if exc.code in (400, 401, 403, 404):  # wrong key, model name or request
            raise AIError("ai_setup", 502, exc.code) from None
        raise AIError("ai_failed", 502, exc.code) from None
    except (TimeoutError, socket.timeout):
        raise AIError("ai_timeout", 504) from None
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, (TimeoutError, socket.timeout)):
            raise AIError("ai_timeout", 504) from None
        raise AIError("ai_failed") from None
    except (OSError, ValueError):  # dropped connection or a body that is not JSON
        raise AIError("ai_failed") from None


def _with_retries(payload: dict, model: str, api_key: str, deadline: float) -> dict:
    attempt, schema_removed = 0, False
    while True:
        remaining = deadline - time.monotonic()
        if remaining < 2:
            raise AIError("ai_timeout", 504)
        attempt += 1
        monitoring.count("provider_requests")
        try:
            body = send(payload, model, api_key, min(config.ATTEMPT_TIMEOUT, remaining))
            breaker.record(model, True)
            return body
        except AIError as exc:
            monitoring.count("provider_errors")
            if exc.http_code == 400 and not schema_removed:  # schema not accepted: ask for plain JSON
                payload, schema_removed, attempt = _without_schema(payload), True, attempt - 1
                continue
            # A usage limit or wrong setup will not fix itself, so only temporary problems are retried.
            temporary = exc.key == "ai_timeout" or (exc.key == "ai_failed" and exc.http_code in RETRY_CODES | {0})
            if temporary:
                breaker.record(model, False)
            limit = 2 if exc.key == "ai_timeout" else MAX_ATTEMPTS
            if not temporary or attempt >= limit:
                raise
            monitoring.count("retries")
            sleep(min(2 ** (attempt - 1), 8) + random.random() / 2)


def generate(payload: dict, models: list, api_key: str, deadline: float) -> tuple:
    """Try each model in turn. Returns (response body, model used)."""
    problem = AIError("ai_failed")
    for position, model in enumerate(dict.fromkeys(m for m in models if m)):
        if not breaker.allow(model):
            continue
        if position:
            monitoring.count("model_fallbacks")
        limits.check_budget(payload)
        try:
            body = _with_retries(payload, model, api_key, deadline)
        except AIError as exc:
            problem = exc
            if exc.http_code in (401, 403):  # a bad key fails for every model
                break
            continue
        limits.record_usage(body.get("usageMetadata"))
        return body, model
    raise problem


def parts_of(body: dict) -> list:
    """The parts of the model's reply, or a clear error if it was blocked or cut off."""
    try:
        if body.get("promptFeedback", {}).get("blockReason"):
            raise AIError("ai_blocked", 400)
        candidate = body["candidates"][0]
        reason = candidate.get("finishReason", "STOP")
        if reason in ("SAFETY", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII"):
            raise AIError("ai_blocked", 400)
        if reason != "STOP":  # cut off part way
            raise AIError("ai_bad_reply")
        parts = candidate["content"]["parts"]
        if not isinstance(parts, list) or not all(isinstance(p, dict) for p in parts):
            raise AIError("ai_bad_reply")
        return parts
    except (KeyError, IndexError, TypeError, AttributeError):
        raise AIError("ai_bad_reply") from None


def text_of(parts: list) -> str:
    return "".join(p.get("text", "") for p in parts if not p.get("thought"))
