"""
End-to-end RAG pipeline: classify -> retrieve -> generate.

This module is the single entry point used by both the CLI test scripts
and the Streamlit UI.
"""

from __future__ import annotations

from src.generator import NOT_KNOWN_ANSWER, generate_answer
from src.retriever import format_context_for_prompt, retrieve_context


def _sources_from_results(results: list[dict]) -> list[dict]:
    return [
        {
            "entity": r.get("entity", ""),
            "type": r.get("type", ""),
            "source_url": r.get("source_url", ""),
            "title": r.get("title", ""),
            "chunk_index": r.get("chunk_index", 0),
            "distance": r.get("distance"),
        }
        for r in results
    ]


def answer_question(query: str, show_context: bool = False) -> dict:
    """Run the full RAG pipeline for a single user query.

    Returns a dictionary with the answer, the retrieved sources, the
    classification, and (optionally) the formatted context.
    """
    if not query or not query.strip():
        return {
            "query": query,
            "answer": "Please type a question.",
            "classification": None,
            "sources": [],
            "context": "",
        }

    retrieval = retrieve_context(query)
    results = retrieval["results"]
    classification = retrieval["classification"]

    if not results:
        return {
            "query": query,
            "answer": NOT_KNOWN_ANSWER,
            "classification": classification,
            "sources": [],
            "context": "" if not show_context else "(no context retrieved)",
        }

    formatted_context = format_context_for_prompt(results)
    answer = generate_answer(query, formatted_context)

    return {
        "query": query,
        "answer": answer,
        "classification": classification,
        "sources": _sources_from_results(results),
        "context": formatted_context if show_context else "",
    }
