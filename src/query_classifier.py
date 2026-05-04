"""
Rule-based query classifier.

The assignment explicitly allows simple keyword/rule-based logic for
deciding whether a question is about a person, a place, or both. Using
an LLM here would be unnecessary cost and would make the classification
harder to reason about during the demo.

Strategy:
1. Look for exact entity-name matches against `REQUIRED_PEOPLE` /
   `REQUIRED_PLACES`. This catches the common "Compare X and Y" cases.
2. If no entity matches, fall back to a small list of person-hint and
   place-hint words.
3. If everything fails, classify as "unknown" — at retrieval time we
   then search across all chunks with no metadata filter.

Returns
-------
{
    "query_type": "person" | "place" | "both" | "unknown",
    "matched_people": [...],
    "matched_places": [...],
    "reason": "..."
}
"""

from __future__ import annotations

import re

from src.entities import REQUIRED_PEOPLE, REQUIRED_PLACES


_PERSON_HINTS = {
    "person",
    "people",
    "who",
    "born",
    "died",
    "scientist",
    "physicist",
    "artist",
    "footballer",
    "soccer",
    "singer",
    "writer",
    "inventor",
    "philosopher",
    "painter",
    "musician",
    "author",
    "engineer",
    "queen",
    "king",
    "president",
    "leader",
    "athlete",
    "actor",
    "actress",
    "known for",
    "biography",
    "life of",
}

_PLACE_HINTS = {
    "place",
    "where",
    "located",
    "tower",
    "mountain",
    "city",
    "country",
    "landmark",
    "monument",
    "built",
    "visited",
    "wall",
    "wonder",
    "ruins",
    "river",
    "lake",
    "ocean",
    "valley",
    "canyon",
    "palace",
    "temple",
    "church",
    "mosque",
    "stadium",
    "bridge",
    "tomb",
    "pyramid",
    "site",
    "located in",
}


def normalize_query(query: str) -> str:
    """Lowercase and collapse whitespace."""
    if not query:
        return ""
    return re.sub(r"\s+", " ", query.strip().lower())


def _name_matches(query_lower: str, name: str) -> bool:
    """Match a full entity name inside the query."""
    pattern = r"\b" + re.escape(name.lower()) + r"\b"
    return re.search(pattern, query_lower) is not None


def _hint_matches(query_lower: str, hints: set[str]) -> bool:
    """
    Match keyword hints safely.

    Single-word hints must match as complete words.
    Example:
    - "city" matches "Which city is the Eiffel Tower in?"
    - "city" does NOT match "electricity"

    Multi-word hints are matched as phrases.
    Example:
    - "known for" matches "What is Tesla known for?"
    """
    for hint in hints:
        if " " in hint:
            if hint in query_lower:
                return True
        else:
            pattern = r"\b" + re.escape(hint) + r"\b"
            if re.search(pattern, query_lower):
                return True
    return False


def classify_query(query: str) -> dict:
    """Classify a user query as person, place, both, or unknown."""
    q_lower = normalize_query(query)

    matched_people = [
        name for name in REQUIRED_PEOPLE
        if _name_matches(q_lower, name)
    ]

    matched_places = [
        name for name in REQUIRED_PLACES
        if _name_matches(q_lower, name)
    ]

    if matched_people and matched_places:
        return {
            "query_type": "both",
            "matched_people": matched_people,
            "matched_places": matched_places,
            "reason": "Query mentions at least one person and at least one place.",
        }

    if matched_people:
        return {
            "query_type": "person",
            "matched_people": matched_people,
            "matched_places": [],
            "reason": f"Query mentions known person(s): {', '.join(matched_people)}.",
        }

    if matched_places:
        return {
            "query_type": "place",
            "matched_people": [],
            "matched_places": matched_places,
            "reason": f"Query mentions known place(s): {', '.join(matched_places)}.",
        }

    # Fall back to keyword hints.
    person_hint_hit = _hint_matches(q_lower, _PERSON_HINTS)
    place_hint_hit = _hint_matches(q_lower, _PLACE_HINTS)

    if person_hint_hit and place_hint_hit:
        return {
            "query_type": "both",
            "matched_people": [],
            "matched_places": [],
            "reason": "Both person-related and place-related keywords detected.",
        }

    if person_hint_hit:
        return {
            "query_type": "person",
            "matched_people": [],
            "matched_places": [],
            "reason": "Person-related keywords detected.",
        }

    if place_hint_hit:
        return {
            "query_type": "place",
            "matched_people": [],
            "matched_places": [],
            "reason": "Place-related keywords detected.",
        }

    return {
        "query_type": "unknown",
        "matched_people": [],
        "matched_places": [],
        "reason": "No entity name or keyword match — searching across all data.",
    }
