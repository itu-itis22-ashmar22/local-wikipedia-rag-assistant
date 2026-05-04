"""
Local answer generation via Ollama.

The prompt is intentionally strict: the model is told to use only the
retrieved context and to fall back to a fixed "I don't know" string
when the context does not support an answer. This is the main lever
the assignment gives us for reducing hallucination on a small local
model.
"""

from __future__ import annotations

import re

import config

try:
    import ollama  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `ollama` Python package is required. "
        "Install it with `pip install ollama` because it is listed in requirements.txt."
    ) from exc


# Required exact phrasing for the missing-data case.
NOT_KNOWN_ANSWER = "I don't know based on the local Wikipedia data."


def build_grounded_prompt(query: str, context: str) -> str:
    """Construct the full prompt sent to the local LLM."""
    return (
        "SYSTEM INSTRUCTION:\n"
        "You are a local Wikipedia RAG assistant.\n"
        "You must answer ONLY using the retrieved local Wikipedia context below.\n"
        "Do not use outside knowledge, memory, assumptions, or general world knowledge.\n"
        "Do not invent dates, measurements, achievements, locations, visitor counts, "
        "UNESCO status, awards, relationships, rankings, symbolism, or historical claims.\n"
        "If a detail is not directly supported by the retrieved context, omit it.\n"
        "If the context does not contain enough information to answer, reply exactly with:\n"
        f"\"{NOT_KNOWN_ANSWER}\"\n\n"
        "Answer style rules:\n"
        "- Write maximum 3 sentences.\n"
        "- Do not write a long paragraph.\n"
        "- Answer the user's question directly.\n"
        "- Do not include visitor counts, UNESCO status, Seven Wonders claims, symbolism, "
        "social history, politics, or extra background unless those exact facts appear in the retrieved context.\n"
        "- If giving measurements, dates, names, or locations, copy them carefully from the context.\n"
        "- For measurements, preserve whether the context says including or excluding the pedestal.\n"
        "- For comparison questions, compare only direct facts from the retrieved context.\n"
        "- For comparison questions, do not invent comparison categories such as patents, awards, politics, "
        "democracy, visitor counts, symbolism, or rankings unless the user asks for them and the context directly supports them.\n"
        "- For broad comparison questions, compare basic identity, field or location, and what each entity is known for.\n"
        "- If the context is partial, say that the local data only partially supports the answer.\n"
        "- Do not add extra facts just because they sound relevant.\n\n"
        f"RETRIEVED CONTEXT:\n{context}\n\n"
        f"USER QUESTION:\n{query}\n\n"
        "ANSWER:"
    )


def _friendly_ollama_error(exc: Exception) -> RuntimeError:
    """Convert common Ollama errors into helpful project-level messages."""
    msg = str(exc).lower()

    if "connection" in msg or "refused" in msg or "connect" in msg:
        return RuntimeError("Ollama is not running. Start it with: `ollama serve`.")

    if "model" in msg and ("not found" in msg or "pull" in msg or "missing" in msg):
        return RuntimeError(
            f"Generation model not found. "
            f"Pull it with: `ollama pull {config.GENERATION_MODEL}`."
        )

    return RuntimeError(f"Ollama generation error: {exc}")


def _limit_to_three_sentences(text: str) -> str:
    """Keep generated answers short and demo-safe."""
    cleaned = text.strip()

    if not cleaned:
        return NOT_KNOWN_ANSWER

    if cleaned == NOT_KNOWN_ANSWER:
        return NOT_KNOWN_ANSWER

    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    limited = " ".join(sentences[:3]).strip()

    return limited or NOT_KNOWN_ANSWER


def generate_answer(query: str, context: str) -> str:
    """Run the local LLM and return its plain-text answer."""
    if not context or not context.strip():
        return NOT_KNOWN_ANSWER

    prompt = build_grounded_prompt(query, context)

    try:
        response = ollama.generate(
            model=config.GENERATION_MODEL,
            prompt=prompt,
            options={
                "temperature": 0.0,
                "top_p": 0.2,
                "num_predict": 120,
            },
        )
    except Exception as exc:  # noqa: BLE001
        raise _friendly_ollama_error(exc) from exc

    if isinstance(response, dict):
        text = response.get("response", "")
    else:  # pragma: no cover — different ollama client versions.
        text = getattr(response, "response", "") or str(response)

    text = text.strip()

    if not text:
        return NOT_KNOWN_ANSWER

    # Normalize common model variants of the fallback answer.
    lowered = text.lower().strip()
    if lowered in {
        "i don't know.",
        "i do not know.",
        "i don't know",
        "i do not know",
    }:
        return NOT_KNOWN_ANSWER

    return _limit_to_three_sentences(text)
