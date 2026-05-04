"""
Reset local data directories.

By default, raw Wikipedia files are preserved.  Pass `--all` to wipe
everything (including raw data).

Usage:
    python scripts/reset_data.py --chroma
    python scripts/reset_data.py --processed
    python scripts/reset_data.py --all
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config  # noqa: E402


def _wipe(path: Path, label: str) -> None:
    if path.exists():
        if path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()
        print(f"  · deleted {label}: {path}")
    else:
        print(f"  · nothing to delete for {label}: {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Reset local data folders.")
    parser.add_argument("--chroma", action="store_true", help="Delete the Chroma DB.")
    parser.add_argument(
        "--processed",
        action="store_true",
        help="Delete data/processed/ (chunks.jsonl, etc.).",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Delete chroma, processed AND raw Wikipedia data.",
    )
    args = parser.parse_args()

    if not (args.chroma or args.processed or args.all):
        parser.print_help()
        return 1

    print("=" * 70)
    print("Local Wikipedia RAG Assistant — reset")
    print("=" * 70)

    if args.chroma or args.all:
        _wipe(config.CHROMA_DIR, "Chroma database")
        # Re-create empty folder so .gitkeep stays meaningful.
        config.CHROMA_DIR.mkdir(parents=True, exist_ok=True)

    if args.processed or args.all:
        if config.PROCESSED_DIR.exists():
            for item in config.PROCESSED_DIR.iterdir():
                if item.name == ".gitkeep":
                    continue
                _wipe(item, f"processed file {item.name}")

    if args.all:
        _wipe(config.PEOPLE_RAW_DIR, "raw people")
        _wipe(config.PLACES_RAW_DIR, "raw places")
        config.PEOPLE_RAW_DIR.mkdir(parents=True, exist_ok=True)
        config.PLACES_RAW_DIR.mkdir(parents=True, exist_ok=True)

    print("=" * 70)
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
