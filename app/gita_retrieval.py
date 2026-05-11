import json
from functools import lru_cache
from pathlib import Path


DATA_PATH = Path(__file__).resolve().parent / "data" / "gita_verses.json"


@lru_cache
def load_verses() -> list[dict]:
    with DATA_PATH.open("r", encoding="utf-8") as file:
        return json.load(file)


def retrieve_gita_context(query: str, limit: int = 3) -> list[dict]:
    query_terms = {term.strip(".,?!:;").lower() for term in query.split() if len(term) > 2}
    if not query_terms:
        return []

    scored: list[tuple[int, dict]] = []
    for verse in load_verses():
        tags = {tag.lower() for tag in verse.get("tags", [])}
        text = " ".join(
            [
                verse.get("reference", ""),
                verse.get("plain_meaning", ""),
                " ".join(verse.get("tags", [])),
            ]
        ).lower()
        score = len(query_terms & tags)
        score += sum(1 for term in query_terms if term in text)
        if score > 0:
            scored.append((score, verse))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [verse for _, verse in scored[:limit]]


def format_gita_context(verses: list[dict]) -> str:
    if not verses:
        return "No directly matched Bhagavad Gita verse context was retrieved."

    lines = []
    for verse in verses:
        lines.append(
            f"- {verse['reference']}: {verse['plain_meaning']} "
            f"Tags: {', '.join(verse.get('tags', []))}."
        )
    return "\n".join(lines)
