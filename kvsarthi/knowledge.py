"""School knowledge base. One JSON file is the single source of truth for
both Gemini (whole file goes into the prompt) and the offline templates."""
import json
import re
from pathlib import Path

from .config import DATA_DIR

SECTIONS = ["timings", "subjects", "exams", "facilities", "rules"]
SECTION_TITLES = {
    "timings": "School timings",
    "subjects": "Subjects and streams",
    "exams": "Examinations",
    "facilities": "School facilities",
    "rules": "Rules and policies",
}


def load(path: Path | None = None) -> dict:
    with open(path or DATA_DIR / "knowledge.json", encoding="utf-8") as f:
        return json.load(f)


def is_todo(value: str | None) -> bool:
    return not value or "TODO" in value


def match_score(item: dict, text: str) -> int:
    """Length of the longest name/alias found in the text (0 = no match).
    Longer = more specific, so 'computer lab' beats plain 'lab'."""
    text = text.lower()
    terms = [item["name"].lower(), *[a.lower() for a in item.get("aliases", [])]]
    return max((len(t) for t in terms if re.search(rf"\b{re.escape(t)}\b", text)), default=0)


def to_prompt_text(kb: dict) -> str:
    """Render the whole KB as plain text for the Gemini system prompt.
    Items still marked TODO are listed as 'not available' so the model
    says it does not know instead of guessing."""
    lines = [f"# {kb['school']['name']}"]
    missing = []
    for key, value in kb["school"].items():
        if key == "name":
            continue
        if is_todo(value):
            missing.append(f"school {key}")
        else:
            lines.append(f"- {key}: {value}")
    for section in SECTIONS:
        lines.append(f"\n## {SECTION_TITLES[section]}")
        for item in kb[section]:
            if is_todo(item["details"]):
                missing.append(item["name"])
            else:
                lines.append(f"- {item['name']}: {item['details']}")
    if missing:
        lines.append("\n## Information NOT available (say you don't know; "
                     "suggest asking the school office)")
        lines.extend(f"- {m}" for m in missing)
    return "\n".join(lines)
