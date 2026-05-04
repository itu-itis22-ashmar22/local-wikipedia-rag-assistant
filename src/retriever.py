"""
Retrieval layer for the local Wikipedia RAG assistant.

This module connects query classification with Chroma retrieval.

Important behavior:
- If the query mentions an exact entity name, retrieve from that entity only.
- If the query is a broad identity/location/known-for question, include the overview chunk first.
- If the query compares multiple entities, use each entity's overview chunk only.
- If no exact entity is mentioned, fall back to type-based filtering.
- If the query is unknown, search across all data.
"""

from __future__ import annotations

import json

import config
from src.query_classifier import classify_query
from src.vector_store import query_vector_store


def _dedupe_results(results: list[dict]) -> list[dict]:
    """Remove duplicate chunks while preserving order."""
    seen: set[str] = set()
    clean: list[dict] = []

    for item in results:
        chunk_id = item.get("chunk_id") or item.get("id")
        if not chunk_id:
            chunk_id = (
                f"{item.get('entity')}_"
                f"{item.get('chunk_index')}_"
                f"{item.get('text', '')[:20]}"
            )

        if chunk_id in seen:
            continue

        seen.add(chunk_id)
        clean.append(item)

    return clean


def _special_entity_hints(query: str) -> list[str]:
    """
    Small rule-based hints for assignment-style questions.

    These hints help common questions that mention a concept/location
    instead of the exact entity name.
    """
    q = query.lower()
    hinted_entities: list[str] = []

    if "turkey" in q or "istanbul" in q:
        hinted_entities.append("Hagia Sophia")

    if "electricity" in q or "electrical" in q:
        hinted_entities.append("Nikola Tesla")

    return hinted_entities


def _is_comparison_query(query: str, entities: list[str]) -> bool:
    """
    Detect comparison-style questions.

    If multiple exact entities are present, we treat it as comparison-like
    because the answer usually needs overview facts from each entity.
    """
    q = query.lower()

    comparison_words = {
        "compare",
        "comparison",
        "difference",
        "differences",
        "similar",
        "similarities",
        "versus",
        " vs ",
    }

    return len(entities) > 1 or any(word in q for word in comparison_words)


def _needs_overview_first(query: str) -> bool:
    """
    Detect broad questions where the Wikipedia intro chunk is usually best.

    Examples:
    - Who was Albert Einstein?
    - Who was Albert Einstein and what is he known for?
    - What is Machu Picchu?
    - Where is the Eiffel Tower located?
    - Why is Nikola Tesla famous?
    """
    q = query.lower()

    overview_phrases = {
        "who was",
        "who is",
        "what is",
        "what was",
        "known for",
        "where is",
        "where was",
        "located",
        "famous",
        "why is",
    }

    return any(phrase in q for phrase in overview_phrases)


def _overview_query_for_entity(entity: str, original_query: str) -> str:
    """
    Build a fallback retrieval query if chunk 0 is missing.

    Normally comparison and broad overview questions should use chunk 0 directly.
    This function is only used as a backup if chunk 0 cannot be found in chunks.jsonl.
    """
    q = original_query.lower()

    if any(word in q for word in ["where", "located", "location"]):
        return f"{entity} location located in place overview"

    if any(
        word in q
        for word in ["known for", "famous", "discover", "discovered", "invent", "invented"]
    ):
        return f"{entity} known for famous achievements overview"

    return f"{entity} overview known for major facts"


def _load_overview_chunk(entity: str) -> dict | None:
    """
    Load chunk 0 for an entity from chunks.jsonl.

    For Wikipedia-style pages, chunk 0 usually contains the clean intro:
    what the entity is, where/when, and what it is known for.
    This is better for comparison and broad identity questions than random deep chunks.
    """
    if not config.CHUNKS_FILE.exists():
        return None

    with config.CHUNKS_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            chunk = json.loads(line)

            if chunk.get("entity") == entity and chunk.get("chunk_index") == 0:
                return {
                    "chunk_id": chunk.get("chunk_id"),
                    "text": chunk.get("text", ""),
                    "entity": chunk.get("entity"),
                    "type": chunk.get("type"),
                    "source_url": chunk.get("source_url"),
                    "title": chunk.get("title"),
                    "chunk_index": chunk.get("chunk_index"),
                    "distance": 0.0,
                }

    return None


def build_metadata_filter(classification: dict) -> dict | None:
    """
    Build a broad metadata filter from query classification.

    Exact entity filtering is handled separately in retrieve_context().
    """
    query_type = classification.get("query_type")

    if query_type == "person":
        return {"type": "person"}

    if query_type == "place":
        return {"type": "place"}

    return None


def _retrieve_for_exact_entities(
    query: str,
    entities: list[str],
    per_entity_k: int = 2,
) -> list[dict]:
    """
    Retrieve chunks for exact matched entities.

    Comparison questions:
    - use only overview chunk 0 for each entity

    Broad single-entity questions:
    - include overview chunk 0 first
    - then add semantic results from the same entity
    """
    all_results: list[dict] = []
    is_comparison = _is_comparison_query(query, entities)
    needs_overview = _needs_overview_first(query)

    for entity in entities:
        overview_chunk = _load_overview_chunk(entity)

        if is_comparison:
            if overview_chunk:
                all_results.append(overview_chunk)
                continue

            # Fallback only if chunk 0 is missing.
            focused_query = _overview_query_for_entity(entity, query)
            result = query_vector_store(
                query=focused_query,
                where={"entity": entity},
                top_k=1,
            )
            all_results.extend(result.get("results", []))
            continue

        if needs_overview and overview_chunk:
            all_results.append(overview_chunk)

        # Normal single-entity question: use semantic retrieval inside that entity.
        result = query_vector_store(
            query=query,
            where={"entity": entity},
            top_k=per_entity_k,
        )
        all_results.extend(result.get("results", []))

    return all_results


def retrieve_context(query: str, top_k: int = config.TOP_K) -> dict:
    """
    Classify the query, retrieve relevant chunks, and return structured context.
    """
    classification = classify_query(query)

    matched_people = classification.get("matched_people", [])
    matched_places = classification.get("matched_places", [])

    exact_entities = matched_people + matched_places

    # Add small assignment-style semantic hints.
    for hinted_entity in _special_entity_hints(query):
        if hinted_entity not in exact_entities:
            exact_entities.append(hinted_entity)

    # Best path: if we know the exact entity, retrieve only that entity.
    if exact_entities:
        results = _retrieve_for_exact_entities(
            query=query,
            entities=exact_entities,
            per_entity_k=2,
        )
        results = _dedupe_results(results)

        return {
            "query": query,
            "classification": classification,
            "filter": {"entity": exact_entities},
            "results": results,
        }

    # Fallback path: no exact entity, so use type-level filtering.
    metadata_filter = build_metadata_filter(classification)

    result = query_vector_store(
        query=query,
        where=metadata_filter,
        top_k=top_k,
    )

    results = _dedupe_results(result.get("results", []))

    return {
        "query": query,
        "classification": classification,
        "filter": metadata_filter,
        "results": results,
    }


def format_context_for_prompt(results: list[dict]) -> str:
    """
    Format retrieved chunks into a clear prompt context for the local LLM.
    """
    if not results:
        return ""

    parts: list[str] = []

    for i, item in enumerate(results, start=1):
        entity = item.get("entity", "Unknown entity")
        entity_type = item.get("type", "unknown")
        source_url = item.get("source_url", "")
        title = item.get("title", entity)
        chunk_index = item.get("chunk_index", "")
        text = item.get("text", "")

        parts.append(
            f"[Source {i}]\n"
            f"Entity: {entity}\n"
            f"Type: {entity_type}\n"
            f"Title: {title}\n"
            f"Chunk index: {chunk_index}\n"
            f"URL: {source_url}\n"
            f"Text:\n{text}"
        )

    return "\n\n".join(parts)
