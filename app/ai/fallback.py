"""10. Fallback: when no checked AI answer is possible, show the reader's own words.

Nothing here is generated, so nothing can be made up.
"""
from app.ai import checks, context
from app.messages import message
from app.services.text_utils import split_sentences


def _key_sentences(text: str, language: str, limit: int) -> list:
    sentences = split_sentences(text)
    warnings = set(checks.caution_sentences(text, checks.language_of(text, language)))
    chosen = [s for s in sentences if s in warnings]  # every warning stays
    for sentence in sentences:
        if len(chosen) >= limit:
            break
        if sentence not in chosen:
            chosen.append(sentence)
    return sorted(chosen, key=sentences.index)


def reply_for(task: str, text: str, question: str, language: str):
    """A safe reply, or None if only an error message makes sense."""
    reply = {"task": task, "language": language, "fallback": True}
    if task in ("simplify", "explain"):
        reply["result"] = text
        reply["notice"] = message("fallback_original", language)
    elif task == "summary":
        reply["result"] = " ".join(_key_sentences(text, language, 3))
        reply["notice"] = message("fallback_sentences", language)
    elif task == "visual_outline":
        labels = _key_sentences(text, language, 7)
        reply.update(checks.outline(message("outline_title", language), labels))
        reply["notice"] = message("fallback_sentences", language)
    elif task == "voice_question":
        hits = context.relevant_sentences(text, question, top=1)
        reply["found_in_passage"] = False
        reply["result"] = message("fallback_answer", language) + (f" “{hits[0]}”" if hits else "")
        reply["notice"] = message("fallback_sentences", language)
    elif task == "define" and context.lookup_glossary(question, language):
        reply["result"] = context.lookup_glossary(question, language)
        reply["notice"] = message("fallback_glossary", language)
    else:
        return None
    return reply
