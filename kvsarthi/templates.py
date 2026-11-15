"""Offline answers. Pipeline for a question:

  intent classifier -> social/contact/out-of-scope replies are fixed templates
  everything else   -> retrieval (retriever.py) finds the matching school facts,
                       then a template formats them.

The answer only ever contains text from the knowledge base, so it never
invents anything. Facts still marked TODO are reported as unknown."""
import re

from . import knowledge as K
from .retriever import CONTENT_SECTIONS, clean, select, split_question, Retriever

CONTENT_INTENTS = set(CONTENT_SECTIONS)
OFFICE = "Please check with the school office for this."

TOPIC_LIST = ["School timings", "Subjects and streams", "Examinations",
              "School facilities", "School rules", "How to contact the school"]
TOPICS = "\n".join(f"- {t}" for t in TOPIC_LIST)   # markdown bullets, one per line

MAX_FACTS = 3            # show at most this many facts in one answer
WEAK_SCORE = 0.20        # below this, a short follow-up borrows the last topic

# Words that only name a topic. "exams" or "school timings" alone is a broad
# question, so we show a menu for that topic instead of guessing one fact.
SECTION_WORDS = {
    "timings": {"timing", "timings", "time", "times", "schedule"},
    "subjects": {"subject", "subjects", "stream", "streams", "course", "courses"},
    "exams": {"exam", "exams", "examination", "examinations", "test", "tests"},
    "facilities": {"facility", "facilities"},
    "rules": {"rule", "rules", "policy", "policies"},
}

# split sentences, but not at abbreviations like "Rs. 5" (next char must be a capital or "(")
_SENTENCE_END = re.compile(r"(?<=[a-z0-9\)])\.\s+(?=[A-Z(])")


def _sentences(text: str) -> list[str]:
    return [p.strip().rstrip(".") for p in _SENTENCE_END.split(text.strip()) if p.strip()]


def _fmt(item: dict) -> str:
    """One fact as a markdown block: bold title, then one line per sentence."""
    name = item["name"]
    if K.is_todo(item["details"]):
        return f"**{name}**\n\nI don't have this information yet. {OFFICE}"
    parts = _sentences(item["details"])
    if len(parts) == 1:
        return f"**{name}:** {parts[0]}"
    return f"**{name}**\n\n" + "\n".join(f"- {p}" for p in parts)


def _menu(title: str, items: list[dict]) -> str:
    known = [i for i in items if not K.is_todo(i["details"])]
    if not known:
        return f"I don't have {title.lower()} details yet. {OFFICE}"
    lines = "\n".join(f"- {i['name']}" for i in known)
    return f"Here is what I can tell you about {title.lower()}. Ask me about any of these:\n\n{lines}"


# Which school-info fields to show, depending on what the student asked about.
CONTACT_DEFAULT = ["address", "phone", "email", "website", "principal", "office_hours"]
CONTACT_TOPICS = [
    (re.compile(r"\b(code|codes|affiliation|affiliated|udise)\b", re.I),
     ["kv_code", "cbse_affiliation_no", "cbse_school_code"]),
    (re.compile(r"\b(facebook|youtube|twitter|instagram|social|x)\b", re.I), ["social_media"]),
    (re.compile(r"\b(about|history|started|established|founded|genesis|2019)\b", re.I), ["about"]),
]


def _contact(message: str, kb: dict) -> str:
    keys = CONTACT_DEFAULT
    for pattern, topic_keys in CONTACT_TOPICS:
        if pattern.search(message):
            keys = topic_keys
            break
    lines = [f"- **{k.replace('_', ' ').title()}:** {kb['school'][k]}" for k in keys
             if k in kb["school"] and not K.is_todo(kb["school"][k])]
    if not lines:
        return f"I don't have that information yet. {OFFICE}"
    return f"**{kb['school']['name']}**\n\n" + "\n".join(lines)


def _topic_only(message: str):
    """If the question only names a topic ('exams', 'school timings'), return that section."""
    words = set(clean(message).split())
    if not words:
        return None
    for section, names in SECTION_WORDS.items():
        if words <= names:
            return section
    return None


def _retrieve(message: str, intent: str, state, retriever: Retriever):
    """Return the facts (list of Hit) that answer the message."""
    hint = intent if intent in CONTENT_INTENTS else None
    chosen, seen = [], set()
    for part in split_question(message):          # "start and end" -> two questions
        sel = select(retriever.search(part, hint))
        weak = not sel or sel[0].score < WEAK_SCORE
        if weak and state.last_item and len(part.split()) <= 5:
            # short follow-up ("and chemistry?"): add the topic we were just on
            sel2 = select(retriever.search(f"{part} {state.last_item}", hint))
            if sel2 and (not sel or sel2[0].score > sel[0].score):
                sel = sel2
        for h in sel:
            if h.item["name"] not in seen:
                seen.add(h.item["name"])
                chosen.append(h)
    return chosen


def _content(message: str, intent: str, state, kb: dict, retriever: Retriever):
    section = _topic_only(message)
    if section:
        state.last_intent, state.last_item = section, None
        return _menu(K.SECTION_TITLES[section], kb[section])
    hits = _retrieve(message, intent, state, retriever)
    if not hits:
        return None
    if len(hits) > MAX_FACTS:                      # too many matches: let the student pick
        names = "\n".join(f"- {h.item['name']}" for h in hits[:6])
        return f"A few things match your question. Which one do you mean?\n\n{names}"
    state.last_item, state.last_intent = hits[0].item["name"], hits[0].section
    return "\n\n".join(_fmt(h.item) for h in hits)


def respond(intent: str, message: str, state, kb: dict, retriever: Retriever | None = None) -> str:
    name = kb["school"]["name"]
    if intent == "greeting":
        return f"Hi! I'm KV Sarthi, your guide to {name}. You can ask me about:\n\n{TOPICS}"
    if intent == "thanks":
        return "You're welcome! Ask me anything about school anytime."
    if intent == "goodbye":
        return "Bye! Come back anytime you have a question about school."
    if intent == "about_bot":
        return f"I'm KV Sarthi, a school chatbot. I can help with:\n\n{TOPICS}"
    if intent == "out_of_scope":
        return f"I can only help with questions about {name}, such as:\n\n{TOPICS}"
    if intent == "contact":
        return _contact(message, kb)
    retriever = retriever or Retriever(kb)
    text = _content(message, intent, state, kb, retriever)
    if text:
        return text
    return f"I'm not sure I understood that. I can help with:\n\n{TOPICS}\n\nCould you rephrase?"
