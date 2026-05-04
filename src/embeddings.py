"""
Local embeddings via Ollama.

Why Ollama?
-----------
The assignment requires a local embedding model and forbids external
APIs.  Ollama makes it trivial to run `nomic-embed-text` on a normal
laptop.  We call the `ollama` Python package directly so the embedding
step is fully visible — no LangChain wrapper, no hidden behaviour.
"""

from __future__ import annotations

from typing import Iterable

import config

try:
    import ollama  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `ollama` Python package is required. "
        "Install it with `pip install ollama` (it is already in requirements.txt)."
    ) from exc


def _friendly_ollama_error(exc: Exception) -> RuntimeError:
    msg = str(exc).lower()
    if "connection" in msg or "refused" in msg or "connect" in msg:
        return RuntimeError(
            "Ollama is not running. Start it with: `ollama serve`."
        )
    if "model" in msg and ("not found" in msg or "pull" in msg or "missing" in msg):
        return RuntimeError(
            f"Embedding model not found. "
            f"Pull it with: `ollama pull {config.EMBEDDING_MODEL}`."
        )
    return RuntimeError(f"Ollama embedding error: {exc}")


def get_embedding(text: str, is_query: bool = False) -> list[float]:
    """Return the embedding vector for a single piece of text."""
    if not text or not text.strip():
        raise ValueError("Cannot embed empty text.")
    
    # nomic-embed-text requires prefixes for proper clustering
    if config.EMBEDDING_MODEL == "nomic-embed-text":
        prefix = "search_query: " if is_query else "search_document: "
        if not text.startswith(prefix):
            text = prefix + text

    try:
        response = ollama.embeddings(model=config.EMBEDDING_MODEL, prompt=text)
    except Exception as exc:  # noqa: BLE001
        raise _friendly_ollama_error(exc) from exc

    embedding = response.get("embedding") if isinstance(response, dict) else getattr(response, "embedding", None)
    if not embedding:
        raise RuntimeError(
            "Ollama returned an empty embedding. "
            f"Is `{config.EMBEDDING_MODEL}` an embedding model?"
        )
    return list(embedding)


def get_embeddings_batch(texts: Iterable[str]) -> list[list[float]]:
    """Embed a list of texts.  Simple sequential loop with progress prints."""
    texts = list(texts)
    out: list[list[float]] = []
    total = len(texts)
    for idx, text in enumerate(texts, start=1):
        out.append(get_embedding(text))
        if idx % 10 == 0 or idx == total:
            print(f"  embedded {idx}/{total} chunks")
    return out
