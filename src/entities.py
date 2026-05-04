"""
Entities the system ingests from Wikipedia.

The first 10 names in each list are the assignment-required minimum.
Ten additional famous people and places are included so the system has
the required 20+20 minimum.
"""

# 20 famous people. The first 10 are the required assignment minimum.
REQUIRED_PEOPLE: list[str] = [
    # Required (10)
    "Albert Einstein",
    "Marie Curie",
    "Leonardo da Vinci",
    "William Shakespeare",
    "Ada Lovelace",
    "Nikola Tesla",
    "Lionel Messi",
    "Cristiano Ronaldo",
    "Taylor Swift",
    "Frida Kahlo",
    # Additional (10)
    "Isaac Newton",
    "Stephen Hawking",
    "Mahatma Gandhi",
    "Nelson Mandela",
    "Vincent van Gogh",
    "Pablo Picasso",
    "Wolfgang Amadeus Mozart",
    "Charles Darwin",
    "Mustafa Kemal Atatürk",
    "Steve Jobs",
]

# 20 famous places. The first 10 are the required assignment minimum.
REQUIRED_PLACES: list[str] = [
    # Required (10)
    "Eiffel Tower",
    "Great Wall of China",
    "Taj Mahal",
    "Grand Canyon",
    "Machu Picchu",
    "Colosseum",
    "Hagia Sophia",
    "Statue of Liberty",
    "Pyramids of Giza",
    "Mount Everest",
    # Additional (10)
    "Stonehenge",
    "Petra",
    "Christ the Redeemer (statue)",
    "Acropolis of Athens",
    "Niagara Falls",
    "Sydney Opera House",
    "Buckingham Palace",
    "Mount Fuji",
    "Burj Khalifa",
    "Angkor Wat",
]


def all_entities() -> list[tuple[str, str]]:
    """Return [(entity_name, entity_type), ...] for every required entity."""
    items: list[tuple[str, str]] = []
    for name in REQUIRED_PEOPLE:
        items.append((name, "person"))
    for name in REQUIRED_PLACES:
        items.append((name, "place"))
    return items
