"""
End-to-end smoke test for the full RAG pipeline.

Run from the project root:

    python scripts/test_rag.py
"""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.generator import NOT_KNOWN_ANSWER  # noqa: E402
from src.rag_pipeline import answer_question  # noqa: E402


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


def main() -> int:
    print("=" * 78)
    print("End-to-end RAG test (local Ollama generation)")
    print("=" * 78)

    for category, query in SAMPLE_QUERIES:
        print()
        print(f"[{category}] {query}")
        try:
            result = answer_question(query, show_context=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  ! pipeline failed: {exc}")
            continue

        cls = result["classification"]
        if cls is not None:
            print(f"  classification : {cls['query_type']}  ({cls['reason']})")

        print(f"  answer         : {result['answer']}")

        if result["sources"]:
            entities = []
            for s in result["sources"]:
                label = f"{s.get('entity', '')} ({s.get('type', '')})"
                if label not in entities:
                    entities.append(label)
            print(f"  sources        : {', '.join(entities)}")
        else:
            print("  sources        : (none)")

        grounded = (
            "yes"
            if result["sources"] and result["answer"] != NOT_KNOWN_ANSWER
            else "no / fallback"
        )
        print(f"  grounded?      : {grounded}")
    print()
    print("=" * 78)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
