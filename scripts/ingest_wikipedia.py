"""
Command-line ingestion of Wikipedia articles for the required entities.

Run from the project root:

    python scripts/ingest_wikipedia.py
    python scripts/ingest_wikipedia.py --force   # re-download everything
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Make the project root importable when running this script directly.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.entities import REQUIRED_PEOPLE, REQUIRED_PLACES  # noqa: E402
from src.wiki_ingestor import ingest_entities  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Ingest Wikipedia data locally.")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download pages even if a local copy already exists.",
    )
    args = parser.parse_args()

    print("=" * 70)
    print("Local Wikipedia RAG Assistant — ingestion")
    print("=" * 70)
    print(f"People to ingest: {len(REQUIRED_PEOPLE)}")
    print(f"Places to ingest: {len(REQUIRED_PLACES)}")
    print(f"Force re-download: {args.force}")
    print("-" * 70)

    summary = ingest_entities(REQUIRED_PEOPLE, REQUIRED_PLACES, force=args.force)

    print("-" * 70)
    print("Ingestion summary:")
    print(f"  people  -> ingested={summary['people_ingested']}  skipped={summary['people_skipped']}")
    print(f"  places  -> ingested={summary['places_ingested']}  skipped={summary['places_skipped']}")
    print(f"  errors  -> {len(summary['errors'])}")
    if summary["errors"]:
        print("  error details:")
        for err in summary["errors"]:
            print(f"    - {err}")
    print("=" * 70)

    # Exit non-zero if every single entity failed.
    if summary["people_ingested"] + summary["places_ingested"] == 0 and summary["errors"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
