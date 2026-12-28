"""16. Function calling: two read-only functions the model may ask the app to run."""
from app.ai import context, limits, monitoring, provider
from app.ai.errors import AIError

_WORD = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
DECLARATIONS = [
    {"name": "find_in_passage", "description": "Find the sentences in the reader's passage about a word or topic.",
     "parameters": _WORD},
    {"name": "lookup_glossary", "description": "Look up a word in the team's checked glossary.", "parameters": _WORD},
]
MAX_ROUNDS = 2


def run(name: str, args: dict, passage: str, language: str) -> dict:
    """Only these two names can ever run, and neither changes anything."""
    value = args.get("text") if isinstance(args, dict) else None
    if not isinstance(value, str) or len(value) > 200:
        return {"error": "text must be a short string"}
    if name == "find_in_passage":
        return {"sentences": context.relevant_sentences(passage, value, top=3)}
    if name == "lookup_glossary":
        return {"meaning": context.lookup_glossary(value, language) or "not in the glossary"}
    return {"error": "unknown function"}


def generate(payload: dict, models: list, api_key: str, deadline: float, passage: str, language: str) -> tuple:
    """Let the model call functions, send back the results, and return its final parts."""
    for _ in range(MAX_ROUNDS + 1):
        body, model = provider.generate(payload, models, api_key, deadline)
        parts = provider.parts_of(body)
        calls = [p["functionCall"] for p in parts if isinstance(p.get("functionCall"), dict)]
        if not calls:
            return parts, model
        responses = []
        for call in calls:
            monitoring.count("tool_calls")
            reply = {"name": call.get("name"),
                     "response": run(call.get("name"), call.get("args"), passage, language)}
            if call.get("id"):
                reply["id"] = call["id"]
            responses.append({"functionResponse": reply})
        # The model's turn goes back unchanged (it carries thought signatures).
        payload = {**payload, "contents": payload["contents"] + [
            {"role": "model", "parts": parts}, {"role": "user", "parts": responses}]}
        models = [model]
        limits.check_budget(payload)
    raise AIError("ai_bad_reply")
