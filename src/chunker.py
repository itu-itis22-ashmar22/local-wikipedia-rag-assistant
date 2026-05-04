"""
Document chunking.

Strategy: fixed-size character chunks with overlap.

* `CHUNK_SIZE` and `CHUNK_OVERLAP` come from `config.py`.
* Chunks overlap so that information at chunk boundaries is preserved
  for the embedding model.
* Where possible, chunk boundaries are nudged to the nearest whitespace
  to avoid cutting in the middle of a word.
* Empty / tiny chunks are skipped.

Why character-based instead of token-based?
The assignment asks us to use language-native functionality where
possible.  Character-based chunking is trivial to inspect and does not
depend on a tokenizer library.  In practice, for general English
Wikipedia text, ~1200 characters maps to roughly 200–300 tokens, which
is a sensible window for a local embedding model.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import config
from src.wiki_ingestor import slugify_entity_name


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def normalize_text(text: str) -> str:
    """Light whitespace cleanup that does not destroy paragraph structure."""
    if not text:
        return ""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    # Collapse runs of spaces/tabs.
    text = re.sub(r"[ \t]+", " ", text)
    # Strip trailing spaces on each line.
    text = re.sub(r" +\n", "\n", text)
    # Collapse 3+ blank lines into two.
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def split_text_into_chunks(text: str, chunk_size: int, overlap: int) -> list[str]:
    """Split text into overlapping fixed-size chunks.

    The function avoids cutting words when possible and skips empty
    chunks.  If `overlap >= chunk_size` we fall back to a sane stride
    so we never enter an infinite loop.
    """
    if not text:
        return []
    if chunk_size <= 0:
        raise ValueError("chunk_size must be > 0")

    if overlap < 0:
        overlap = 0
    if overlap >= chunk_size:
        # Defensive: clamp overlap so the loop always advances.
        overlap = chunk_size // 4

    stride = chunk_size - overlap
    chunks: list[str] = []
    n = len(text)
    start = 0

    while start < n:
        end = min(start + chunk_size, n)

        # Try to nudge the boundary back to the nearest whitespace so we
        # do not cut a word in half.
        if end < n:
            window_start = max(start + chunk_size - 100, start + 1)
            ws_end = text.rfind(" ", window_start, end)
            if ws_end != -1 and ws_end > start:
                end = ws_end

        chunk = text[start:end].strip()
        if len(chunk) >= 50:  # skip tiny fragments
            chunks.append(chunk)

        if end >= n:
            break
        start = end - overlap if end - overlap > start else start + stride

    return chunks


# ---------------------------------------------------------------------------
# Article loading + chunk creation
# ---------------------------------------------------------------------------
def _load_articles_from(folder: Path, entity_type: str) -> list[dict]:
    if not folder.exists():
        return []
    out: list[dict] = []
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"! failed to read {path}: {exc}")
            continue
        # Backfill type in case older files do not carry it.
        data.setdefault("type", entity_type)
        out.append(data)
    return out


def load_raw_articles() -> list[dict]:
    """Load every raw Wikipedia JSON file from data/raw/{people,places}."""
    people = _load_articles_from(config.PEOPLE_RAW_DIR, "person")
    places = _load_articles_from(config.PLACES_RAW_DIR, "place")
    return people + places


def create_chunks_from_articles(articles: list[dict]) -> list[dict]:
    """Convert articles into chunk dictionaries with stable IDs."""
    chunks: list[dict] = []
    for article in articles:
        entity = article.get("entity", "")
        entity_type = article.get("type", "")
        url = article.get("url", "")
        title = article.get("title", entity)
        text = normalize_text(article.get("text", ""))

        if not entity or not entity_type or not text:
            continue

        slug = slugify_entity_name(entity)
        pieces = split_text_into_chunks(text, config.CHUNK_SIZE, config.CHUNK_OVERLAP)

        for idx, piece in enumerate(pieces):
            chunk_id = f"{entity_type}_{slug}_{idx:04d}"
            chunks.append(
                {
                    "chunk_id": chunk_id,
                    "entity": entity,
                    "type": entity_type,
                    "source_url": url,
                    "title": title,
                    "chunk_index": idx,
                    "text": piece,
                }
            )
    return chunks


def save_chunks_jsonl(chunks: list[dict]) -> Path:
    """Write chunks to data/processed/chunks.jsonl as JSON-Lines."""
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    out_path = config.CHUNKS_FILE
    with out_path.open("w", encoding="utf-8") as fh:
        for chunk in chunks:
            fh.write(json.dumps(chunk, ensure_ascii=False) + "\n")
    return out_path


# ---------------------------------------------------------------------------
# Top-level orchestration
# ---------------------------------------------------------------------------
def build_chunks() -> dict:
    """Full pipeline: load raw articles, chunk them, and write JSONL."""
    articles = load_raw_articles()
    if not articles:
        return {
            "articles_loaded": 0,
            "chunks_created": 0,
            "output_file": str(config.CHUNKS_FILE),
            "warning": (
                "No raw articles found. Run "
                "`python scripts/ingest_wikipedia.py` first."
            ),
        }

    chunks = create_chunks_from_articles(articles)
    out_path = save_chunks_jsonl(chunks)
    return {
        "articles_loaded": len(articles),
        "chunks_created": len(chunks),
        "output_file": str(out_path),
    }
