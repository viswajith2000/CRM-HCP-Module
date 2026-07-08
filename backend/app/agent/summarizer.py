"""LLM helper that writes a short professional summary for a logged interaction.

Used by the structured-form flow so that even form submissions get an
AI-generated summary. Fails silently (returns "") if the LLM is unreachable,
so logging never breaks because of the AI layer.
"""
from .graph import _build_llm
from ..config import GROQ_MODEL, GROQ_FALLBACK_MODEL

PROMPT = """Write a 1-2 sentence professional CRM summary of this HCP interaction. \
Plain text only, no preamble.

HCP: {hcp}
Type: {itype} on {idate}
Products discussed: {products}
Samples provided: {samples}
Sentiment: {sentiment}
Follow-up required: {follow_up}
Rep notes: {notes}"""


def summarize_interaction(**fields) -> str:
    prompt = PROMPT.format(**fields)
    for model in (GROQ_MODEL, GROQ_FALLBACK_MODEL):
        try:
            result = _build_llm(model).invoke(prompt)
            return (result.content or "").strip()
        except Exception:
            continue
    return ""
