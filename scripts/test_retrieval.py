"""
Smoke-test retrieval (classification + Chroma search) without the LLM.

Run from the project root:

    python scripts/test_retrieval.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.retriever import retrieve_context  # noqa: E402


SAMPLE_QUERIES: list[tuple[str, str]] = [
    ("People",  "Who was Albert Einstein and what is he known for?"),
    ("People",  "What did Marie Curie discover?"),
    ("People",  "Why is Nikola Tesla famous?"),
    ("People",  "Compare Lionel Messi and Cristiano Ronaldo."),
    ("People",  "What is Frida Kahlo known for?"),
    ("Places",  "Where is the Eiffel Tower located?"),
    ("Places",  "Why is the Great Wall of China important?"),
    ("Places",  "What is Machu Picchu?"),
    ("Places",  "What was the Colosseum used for?"),
    ("Places",  "Where is Mount Everest?"),
    ("Mixed",   "Which famous place is located in Turkey?"),
    ("Mixed",   "Which person is associated with electricity?"),
    ("Mixed",   "Compare Albert Einstein and Nikola Tesla."),
    ("Mixed",   "Compare the Eiffel Tower and the Statue of Liberty."),
    ("Failure", "Who is the president of Mars?"),
    ("Failure", "Tell me about a random unknown person John Doe."),
]


def _preview(text: str, n: int = 160) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n].rstrip() + "..."


def main() -> int:
    print("=" * 78)
    print("Retrieval test — query classification + Chroma search (no LLM)")
    print("=" * 78)

    for category, query in SAMPLE_QUERIES:
        print()
        print(f"[{category}] {query}")
        try:
            result = retrieve_context(query)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! retrieval failed: {exc}")
            continue

        cls = result["classification"]
        print(f"  classification : {cls['query_type']}  ({cls['reason']})")
        print(f"  metadata filter: {result['filter']}")

        results = result["results"]
        if not results:
            print("  (no chunks returned)")
            continue

        entities_seen: list[str] = []
        for r in results:
            label = f"{r.get('entity', '')} ({r.get('type', '')})"
            if label not in entities_seen:
                entities_seen.append(label)

        print(f"  top entities  : {', '.join(entities_seen)}")
        for idx, r in enumerate(results[:2], start=1):
            print(
                f"  hit {idx} [{r.get('entity', '')}] "
                f"chunk_index={r.get('chunk_index', '?')} "
                f"distance={r.get('distance')}"
            )
            print(f"    > {_preview(r.get('text', ''))}")
    print()
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
