from flask import Blueprint, jsonify, request

from app.ai import limits, monitoring, review
from app.security import is_admin

from app.messages import LANGUAGES, message
from app.services.ai_service import AIError, assist_text
from app.services.document_service import extract_document
from app.services.ml_service import analyse_text
from app.services.quiz_service import make_quiz
from app.services.spelling_service import suggest_spelling

bp = Blueprint("api", __name__, url_prefix="/api")
TASKS = {"simplify", "explain", "summary", "visual_outline", "voice_question", "define"}


def read_json() -> dict:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def field(data: dict, name: str) -> str:
    value = data.get(name)
    return value.strip() if isinstance(value, str) else ""


def language_of(data) -> str:
    value = data.get("language")
    return value if value in LANGUAGES else "en"


def error(key: str, language: str, status: int = 400):
    return jsonify({"error": message(key, language)}), status


@bp.get("/health")
def health():
    return jsonify({"status": "ok", "service": "ReadMate"})


@bp.post("/analyse")
def analyse():
    data = read_json()
    language, text = language_of(data), field(data, "text")
    if not text:
        return error("need_text", language)
    return jsonify(analyse_text(text, language))


@bp.before_request
def rate_limit():
    """13. Limit the routes that cost money or write to disk."""
    if request.path in ("/api/assist", "/api/feedback", "/api/review"):
        if not limits.allow_request(f"{request.remote_addr or 'unknown'} {request.path}"):
            monitoring.count("rate_limited")
            language = language_of(read_json())
            return error("too_many", language, 429)
    return None


@bp.post("/assist")
def assist():
    data = read_json()
    language, text = language_of(data), field(data, "text")
    task, question = field(data, "task") or "simplify", field(data, "question")
    if not text:
        return error("need_text", language)
    if task not in TASKS:
        return error("bad_task", language)
    if task == "voice_question" and not question:
        return error("need_question", language)
    if task == "define" and not question:
        return error("need_word", language)
    try:
        return jsonify(assist_text(text, task, question=question, language=language,
                                   history=data.get("history")))
    except AIError as exc:
        return error(exc.key, language, exc.status)
    except Exception as exc:
        monitoring.log.error("unexpected error: %s", type(exc).__name__)  # the type only, never the text
        return error("ai_failed", language, 502)


@bp.post("/feedback")
def feedback():
    """25. A rating for one answer. No passage, question or answer is stored."""
    data = read_json()
    language, rating = language_of(data), field(data, "rating")
    facts = review.lookup(field(data, "answer_id"))
    if rating not in ("helpful", "notHelpful") or not facts:
        return error("bad_feedback", language)
    saved = review.append("feedback.jsonl", {"kind": "rating", "rating": rating, "id": field(data, "answer_id"),
                                             **facts})
    return jsonify({"saved": saved})


@bp.post("/review")
def ask_for_review():
    """23. The reader asks a person to check an answer, and agrees to share it."""
    data = read_json()
    language = language_of(data)
    if data.get("consent") is not True or not field(data, "answer"):
        return error("bad_feedback", language)
    if not review.request_review(field(data, "answer_id"), field(data, "question"), field(data, "answer"),
                                 field(data, "note")):
        return error("bad_feedback", language)
    return jsonify({"saved": True})


@bp.get("/admin/metrics")
def metrics():
    """19. Totals for the team. Needs ADMIN_TOKEN in .env."""
    if not is_admin(request):
        return jsonify({"error": "Not found."}), 404
    ratings = [r.get("rating") for r in review.read("feedback.jsonl") if r.get("kind") == "rating"]
    return jsonify({"requests": monitoring.snapshot(), "tokens_today": limits.usage(),
                    "feedback": {name: ratings.count(name) for name in ("helpful", "notHelpful")}})


@bp.post("/quiz")
def quiz():
    data = read_json()
    language, text = language_of(data), field(data, "text")
    if not text:
        return error("need_text", language)
    try:
        return jsonify(make_quiz(text, language))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@bp.post("/spelling")
def spelling():
    data = read_json()
    language, word = language_of(data), field(data, "word")
    if not word:
        return error("need_word", language)
    try:
        return jsonify(suggest_spelling(word, language))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


@bp.post("/documents/extract")
def documents_extract():
    language = language_of(request.form)
    uploaded = request.files.get("file")
    if uploaded is None:
        return error("need_file", language)
    try:
        return jsonify(extract_document(uploaded.filename, uploaded.read(), language))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
