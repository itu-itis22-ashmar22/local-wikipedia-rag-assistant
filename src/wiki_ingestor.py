"""
Wikipedia ingestion.

Downloads English Wikipedia pages for a list of entities, extracts the
readable article body using BeautifulSoup, and saves the result locally
as JSON.

Native-functionality preference: this module uses `requests` for HTTP
and `BeautifulSoup` for HTML parsing instead of a dedicated Wikipedia
library so that the core ingestion logic is visible.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup

import config


# ---------------------------------------------------------------------------
# Naming helpers
# ---------------------------------------------------------------------------
def slugify_entity_name(name: str) -> str:
    """Turn an entity name into a safe lowercase filename slug.

    >>> slugify_entity_name("Albert Einstein")
    'albert_einstein'
    >>> slugify_entity_name("Great Wall of China")
    'great_wall_of_china'
    """
    cleaned = name.strip().lower()
    # Replace non-alphanumeric with underscore.
    cleaned = re.sub(r"[^a-z0-9]+", "_", cleaned)
    # Collapse repeated underscores and trim.
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned


def build_wikipedia_url(entity_name: str) -> str:
    """Build the standard English Wikipedia URL for an entity.

    >>> build_wikipedia_url("Albert Einstein")
    'https://en.wikipedia.org/wiki/Albert_Einstein'
    """
    # Wikipedia's URL convention uses underscores between words and
    # preserves the original capitalization.
    return "https://en.wikipedia.org/wiki/" + entity_name.strip().replace(" ", "_")


# ---------------------------------------------------------------------------
# HTML cleaning
# ---------------------------------------------------------------------------
def clean_wikipedia_html(html: str) -> tuple[str, str]:
    """Extract the article title and a clean text body from raw HTML.

    Returns
    -------
    (title, text)
    """
    soup = BeautifulSoup(html, "html.parser")

    # Page title.
    title_tag = soup.find("h1", id="firstHeading")
    title = title_tag.get_text(strip=True) if title_tag else ""

    # Main article content.
    content = soup.find("div", id="mw-content-text")
    if content is None:
        return title, ""

    # Remove obvious non-article elements.
    selectors_to_drop = [
        "script",
        "style",
        "table",
        "sup.reference",
        "ol.references",
        "div.reflist",
        "div.navbox",
        "div.vertical-navbox",
        "div.hatnote",
        "div.thumb",
        "div.infobox",
        "span.mw-editsection",
        "div.metadata",
        "div.toc",
        "div#toc",
        "div.shortdescription",
        "noscript",
    ]
    for selector in selectors_to_drop:
        for node in content.select(selector):
            node.decompose()

    # Wikipedia exposes the article as a parser-output container.
    parser_output = content.find("div", class_="mw-parser-output") or content

    paragraphs: list[str] = []
    # Iterate over tags in document order
    for node in parser_output.find_all(["p", "h2", "h3", "h4"]):
        name = node.name
        if name == "p":
            text = node.get_text(" ", strip=True)
            if text:
                paragraphs.append(text)
        elif name in {"h2", "h3", "h4"}:
            heading = node.get_text(" ", strip=True)
            # Skip generic Wikipedia tail sections.
            lower = heading.lower()
            if lower in {
                "references",
                "external links",
                "further reading",
                "see also",
                "notes",
                "bibliography",
                "footnotes",
                "citations",
                "sources",
            }:
                # Stop processing — everything after this is metadata.
                break
            if heading:
                paragraphs.append(f"\n{heading}\n")

    text = "\n\n".join(paragraphs)
    # Final whitespace cleanup.
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return title, text


# ---------------------------------------------------------------------------
# Fetch + persist
# ---------------------------------------------------------------------------
def fetch_wikipedia_page(entity_name: str, timeout: int = 20) -> dict:
    """Fetch a Wikipedia page and return the cleaned data dict."""
    url = build_wikipedia_url(entity_name)
    headers = {"User-Agent": config.WIKIPEDIA_USER_AGENT}

    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()

    title, text = clean_wikipedia_html(resp.text)
    if not text:
        raise ValueError(f"Empty article body for {entity_name!r} at {url}")

    return {
        "entity": entity_name,
        "url": url,
        "title": title or entity_name,
        "text": text,
    }


def save_raw_entity(entity_data: dict, entity_type: str) -> Path:
    """Save a fetched entity dict as JSON in the appropriate raw folder."""
    if entity_type not in {"person", "place"}:
        raise ValueError(f"entity_type must be 'person' or 'place', got {entity_type!r}")

    target_dir = config.PEOPLE_RAW_DIR if entity_type == "person" else config.PLACES_RAW_DIR
    target_dir.mkdir(parents=True, exist_ok=True)

    slug = slugify_entity_name(entity_data["entity"])
    out_path = target_dir / f"{slug}.json"

    payload = {
        "entity": entity_data["entity"],
        "type": entity_type,
        "url": entity_data["url"],
        "title": entity_data["title"],
        "text": entity_data["text"],
    }
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return out_path


def _already_exists(entity_name: str, entity_type: str) -> Optional[Path]:
    target_dir = config.PEOPLE_RAW_DIR if entity_type == "person" else config.PLACES_RAW_DIR
    candidate = target_dir / f"{slugify_entity_name(entity_name)}.json"
    return candidate if candidate.exists() else None


def ingest_entities(
    people: list[str],
    places: list[str],
    *,
    force: bool = False,
) -> dict:
    """Ingest every name in `people` and `places`.

    Returns a summary dict suitable for printing.
    """
    summary: dict = {
        "people_ingested": 0,
        "people_skipped": 0,
        "places_ingested": 0,
        "places_skipped": 0,
        "errors": [],
    }

    config.PEOPLE_RAW_DIR.mkdir(parents=True, exist_ok=True)
    config.PLACES_RAW_DIR.mkdir(parents=True, exist_ok=True)

    for entity_type, names in (("person", people), ("place", places)):
        for name in names:
            try:
                existing = _already_exists(name, entity_type)
                if existing and not force:
                    print(f"  · skip (already exists) [{entity_type}] {name}")
                    if entity_type == "person":
                        summary["people_skipped"] += 1
                    else:
                        summary["places_skipped"] += 1
                    continue

                print(f"  · fetch [{entity_type}] {name}")
                data = fetch_wikipedia_page(name)
                path = save_raw_entity(data, entity_type)
                print(f"      -> saved {path.name} ({len(data['text'])} chars)")

                if entity_type == "person":
                    summary["people_ingested"] += 1
                else:
                    summary["places_ingested"] += 1
            except Exception as exc:  # noqa: BLE001 — we want to keep going.
                import traceback
                traceback.print_exc()
                msg = f"{entity_type}:{name} -> {exc}"
                print(f"      ! error: {msg}")
                summary["errors"].append(msg)

    return summary
