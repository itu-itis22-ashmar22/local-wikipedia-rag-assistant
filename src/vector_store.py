"""
Chroma persistent vector store.

Design choice (Option B from the assignment):
We use a SINGLE Chroma collection and rely on metadata filtering to
distinguish people from places.  Reasons:

1. The assignment's retrieval section explicitly allows "filtering" as a
   way to handle the person/place distinction.
2. A single collection means a single embedding pipeline, a single
   persistence directory, and a single query path — fewer moving parts
   for the instructor to inspect.
3. Metadata filtering also makes it easy to support comparison queries
   that span both categories: drop the filter and search the whole
   corpus.
4. Adding a new entity type later (e.g. organization) is just another
   metadata value, not another collection.

Metadata stored on every chunk:
    type        -> "person" | "place"
    entity      -> entity name as it appears in entities.py
    title       -> Wikipedia page title
    source_url  -> Wikipedia URL
    chunk_index -> integer position of the chunk inside the article
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import chromadb

import config
from src.embeddings import get_embedding


# ---------------------------------------------------------------------------
# Loading raw chunks
# ---------------------------------------------------------------------------
def load_chunks() -> list[dict]:
    """Read data/processed/chunks.jsonl into a list of chunk dicts."""
    path = config.CHUNKS_FILE
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python scripts/build_chunks.py` first."
        )
    out: list[dict] = []
    with path.open("r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError as exc:
                print(f"! skipping malformed chunk on line {line_no}: {exc}")
    return out


# ---------------------------------------------------------------------------
# Chroma client / collection
# ---------------------------------------------------------------------------
def get_chroma_client() -> chromadb.PersistentClient:
    """Persistent Chroma client living in `data/chroma/`."""
    config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    return chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def get_or_create_collection(client: chromadb.PersistentClient):
    """Return the collection; create it if it does not exist."""
    return client.get_or_create_collection(name=config.COLLECTION_NAME)


def reset_collection() -> None:
    """Drop and recreate the collection so ingestion is idempotent."""
    client = get_chroma_client()
    try:
        client.delete_collection(name=config.COLLECTION_NAME)
        print(f"  · deleted existing collection: {config.COLLECTION_NAME}")
    except Exception:  # noqa: BLE001 — collection may not exist yet.
        pass
    client.get_or_create_collection(name=config.COLLECTION_NAME)
    print(f"  · created fresh collection: {config.COLLECTION_NAME}")


# ---------------------------------------------------------------------------
# Build the vector store
# ---------------------------------------------------------------------------
def build_vector_store(reset: bool = True) -> dict:
    """Embed every chunk and write it into the Chroma collection."""
    chunks = load_chunks()
    if not chunks:
        return {
            "chunks_loaded": 0,
            "chunks_added": 0,
            "collection_name": config.COLLECTION_NAME,
            "chroma_dir": str(config.CHROMA_DIR),
            "warning": (
                "No chunks to embed. Run `python scripts/build_chunks.py` first."
            ),
        }

    if reset:
        reset_collection()

    client = get_chroma_client()
    collection = get_or_create_collection(client)

    added = 0
    print(f"  · embedding {len(chunks)} chunks with `{config.EMBEDDING_MODEL}` ...")
    for idx, chunk in enumerate(chunks, start=1):
        text = chunk["text"]
        embedding = get_embedding(text)
        collection.add(
            ids=[chunk["chunk_id"]],
            documents=[text],
            embeddings=[embedding],
            metadatas=[
                {
                    "entity": chunk.get("entity", ""),
                    "type": chunk.get("type", ""),
                    "source_url": chunk.get("source_url", ""),
                    "title": chunk.get("title", ""),
                    "chunk_index": int(chunk.get("chunk_index", 0)),
                }
            ],
        )
        added += 1
        if idx % 10 == 0 or idx == len(chunks):
            print(f"      added {idx}/{len(chunks)} to Chroma")

    return {
        "chunks_loaded": len(chunks),
        "chunks_added": added,
        "collection_name": config.COLLECTION_NAME,
        "chroma_dir": str(config.CHROMA_DIR),
    }


# ---------------------------------------------------------------------------
# Querying
# ---------------------------------------------------------------------------
def query_vector_store(
    query: str,
    where: Optional[dict] = None,
    top_k: int = config.TOP_K,
) -> dict:
    """Embed `query`, search Chroma, return a normalized result dict."""
    if not query or not query.strip():
        raise ValueError("Query must not be empty.")

    client = get_chroma_client()
    try:
        collection = client.get_collection(name=config.COLLECTION_NAME)
    except Exception as exc:  # noqa: BLE001
        raise FileNotFoundError(
            f"Chroma collection `{config.COLLECTION_NAME}` was not found at "
            f"{config.CHROMA_DIR}. Run `python scripts/build_vector_store.py` first."
        ) from exc

    embedding = get_embedding(query, is_query=True)

    kwargs: dict = {
        "query_embeddings": [embedding],
        "n_results": top_k,
    }
    if where:
        kwargs["where"] = where

    raw = collection.query(**kwargs)

    docs = (raw.get("documents") or [[]])[0]
    metadatas = (raw.get("metadatas") or [[]])[0]
    distances = (raw.get("distances") or [[]])[0]
    ids = (raw.get("ids") or [[]])[0]

    results: list[dict] = []
    for i, doc in enumerate(docs):
        meta = metadatas[i] if i < len(metadatas) else {}
        results.append(
            {
                "chunk_id": ids[i] if i < len(ids) else "",
                "text": doc,
                "entity": meta.get("entity", ""),
                "type": meta.get("type", ""),
                "source_url": meta.get("source_url", ""),
                "title": meta.get("title", ""),
                "chunk_index": meta.get("chunk_index", 0),
                "distance": distances[i] if i < len(distances) else None,
            }
        )

    return {
        "query": query,
        "where": where,
        "top_k": top_k,
        "results": results,
    }
