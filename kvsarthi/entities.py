"""Tiny rule-based extractor: class, subject, exam. Used for conversation context."""
import re

SUBJECTS = {
    "physics": ["physics"], "chemistry": ["chemistry", "chem"],
    "maths": ["maths", "math", "mathematics"],
    "computer science": ["computer science", "cs"],
    "english": ["english"], "hindi": ["hindi"], "biology": ["biology", "bio"],
    "ai": ["ai", "artificial intelligence"],
    "physical education": ["physical education", "pe"],
    "economics": ["economics"], "accountancy": ["accountancy", "accounts"],
    "business studies": ["business studies"], "history": ["history"],
}
EXAMS = {
    "unit test": ["unit test", "periodic test", "pt1", "pt2"],
    "half yearly": ["half yearly", "half-yearly", "halfyearly"],
    "pre-board": ["pre-board", "preboard", "pre board", "preboards", "pb1", "pb2"],
    "board": ["board exam", "boards", "board exams", "cbse board"],
    "practical": ["practical", "practicals"],
}
CLASS_RE = re.compile(
    r"\b(?:class|std|grade|cls)\s*(10|11|12|9|xii|xi|ix|x)\b"   # \"class 10\", \"class x\"
    r"|\b(9|10|11|12)th\b"                                       # \"10th\"
    r"|\b(xii|xi|ix)\b",                                         # bare roman numerals (not \"x\")
    re.I)
ROMAN = {"ix": "9", "x": "10", "xi": "11", "xii": "12"}


def _find(table: dict, text: str):
    for canon, words in table.items():
        for w in words:
            if re.search(rf"\b{re.escape(w)}\b", text):
                return canon
    return None


def extract(text: str) -> dict:
    t = text.lower()
    out = {"class_level": None, "subject": _find(SUBJECTS, t), "exam": _find(EXAMS, t)}
    m = CLASS_RE.search(t)
    if m:
        raw = next(g for g in m.groups() if g)
        out["class_level"] = ROMAN.get(raw.lower(), raw)
    return {k: v for k, v in out.items() if v}
