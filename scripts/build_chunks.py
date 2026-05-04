"""
Build the chunked corpus from previously-ingested Wikipedia data.

Run from the project root:

    python scripts/build_chunks.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config  # noqa: E402
from src.chunker import build_chunks  # noqa: E402


def main() -> int:
    print("=" * 70)
    print("Local Wikipedia RAG Assistant — chunking")
    print("=" * 70)
    print(f"chunk size : {config.CHUNK_SIZE}")
    print(f"overlap    : {config.CHUNK_OVERLAP}")
    print(f"output     : {config.CHUNKS_FILE}")
    print("-" * 70)

    summary = build_chunks()

    print("Summary:")
    for key, value in summary.items():
        print(f"  {key}: {value}")
    print("=" * 70)

    if summary.get("articles_loaded", 0) == 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
