"""
Build (or rebuild) the local Chroma vector store from chunks.jsonl.

Run from the project root:

    python scripts/build_vector_store.py
    python scripts/build_vector_store.py --no-reset   # add to existing
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config  # noqa: E402
from src.vector_store import build_vector_store  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Embed chunks locally and store them in Chroma."
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do NOT delete the existing collection before adding new chunks.",
    )
    args = parser.parse_args()

    print("=" * 70)
    print("Local Wikipedia RAG Assistant — vector store build")
    print("=" * 70)
    print(f"collection name : {config.COLLECTION_NAME}")
    print(f"chroma dir      : {config.CHROMA_DIR}")
    print(f"embedding model : {config.EMBEDDING_MODEL}")
    print(f"reset           : {not args.no_reset}")
    print("-" * 70)

    summary = build_vector_store(reset=not args.no_reset)

    print("-" * 70)
    print("Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    print("=" * 70)

    if summary.get("chunks_added", 0) == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
