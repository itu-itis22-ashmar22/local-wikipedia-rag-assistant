"""
Central configuration for the Local Wikipedia RAG Assistant.

All paths are absolute and computed from the project root so that the
scripts can be run from anywhere (e.g. `python scripts/build_chunks.py`
from the project root).

The constants are intentionally simple Python values — no env files,
no YAML, no secret management — because the assignment requires the
system to run fully on localhost with no external services.
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PEOPLE_RAW_DIR = RAW_DIR / "people"
PLACES_RAW_DIR = RAW_DIR / "places"

PROCESSED_DIR = DATA_DIR / "processed"
CHUNKS_FILE = PROCESSED_DIR / "chunks.jsonl"
ENTITIES_FILE = PROCESSED_DIR / "entities.json"

CHROMA_DIR = DATA_DIR / "chroma"

# ---------------------------------------------------------------------------
# Models (Ollama, fully local)
# ---------------------------------------------------------------------------
# Default local generation model (lightweight, runs on a normal laptop).
GENERATION_MODEL = "llama3.2:3b"

# Default local embedding model.
EMBEDDING_MODEL = "nomic-embed-text"

# ---------------------------------------------------------------------------
# Chunking strategy
# ---------------------------------------------------------------------------
# Character-based chunking with overlap. Wikipedia articles can be very
# long, so we split them into ~1200-character chunks with a 200-character
# overlap so that information at chunk boundaries is not lost.
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200

# ---------------------------------------------------------------------------
# Vector store
# ---------------------------------------------------------------------------
# A single Chroma collection is used (Option B from the assignment).
# Type information (person/place) is stored in metadata so we can do
# metadata filtering at retrieval time.
COLLECTION_NAME = "wikipedia_rag_chunks"

# Number of chunks to retrieve per query (top-k).
TOP_K = 3

# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------
WIKIPEDIA_USER_AGENT = (
    "LocalWikipediaRAGAssistant/1.0 (blg483e-project3@example.com)"
)
