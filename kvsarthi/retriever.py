"""Local retrieval: find the school facts that best match a question.

Classic NLP steps (all taught in the AI curriculum):
  1. Preprocess: lowercase, remove punctuation and stop words.
  2. Vectorize: TF-IDF turns each fact and the question into numbers.
       - word TF-IDF  -> matches meaning words ("library", "fine")
       - char n-gram TF-IDF -> survives typos ("libary", "timming")
  3. Similarity: cosine similarity between question and every fact.
  4. Add a small bonus when a hand-written keyword (alias) matches exactly.
  5. Rank facts by score; the caller decides how many to show.
"""
import re
from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer

from . import knowledge as K

CONTENT_SECTIONS = ["timings", "subjects", "exams", "facilities", "rules"]

STOP_WORDS = set("""
a an the is are was were am be been do does did can could will would should may
i me my we our you your he she it its they them their this that these those
of in on at to for from by with about as and or but if so than then
what which who whom when where why how any some there here
tell please kindly want need know
kab hai hain kya ka ki ke ko se mein me hota hoti hote kitne kitna kitni
kaun kaise bhi aur toh to ye yeh woh wo
school schools
""".split())

# Facts scoring at least this fraction of the best score are shown together.
RELATIVE_CUTOFF = 0.70
# Below this best score we say we are not sure.
MIN_SCORE = 0.08
# A question word that exactly matches a fact's name or alias is strong evidence.
# The bonus grows with the keyword's length (longer = more specific, e.g.
# "vacation" beats "start") up to a cap.
BONUS_PER_CHAR = 0.02
MAX_KEYWORD_BONUS = 0.20
# If the intent classifier agrees with a fact's section, boost its score.
INTENT_BOOST = 1.15


# "school" is a stop word on purpose: every fact is about the school, so the
# word carries no information (it only made unrelated facts look similar).


def clean(text: str) -> str:
    words = re.findall(r"[a-z0-9\u0900-\u097f]+", text.lower())
    return " ".join(w for w in words if w not in STOP_WORDS)


@dataclass
class Hit:
    section: str
    item: dict
    score: float


class Retriever:
    def __init__(self, kb: dict):
        self.entries = [(s, item) for s in CONTENT_SECTIONS for item in kb[s]]
        docs = [self._doc_text(item) for _, item in self.entries]
        self.word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        self.char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.word_m = self.word.fit_transform(docs)
        self.char_m = self.char.fit_transform(docs)

    @staticmethod
    def _doc_text(item: dict) -> str:
        details = "" if K.is_todo(item["details"]) else item["details"]
        # the name counts double: it is the most informative part of a fact
        return clean(f"{item['name']} {item['name']} {' '.join(item.get('aliases', []))} {details}")

    def search(self, query: str, section_hint: str | None = None) -> list[Hit]:
        q = clean(query)
        if not q:
            return []
        w = (self.word_m @ self.word.transform([q]).T).toarray().ravel()
        c = (self.char_m @ self.char.transform([q]).T).toarray().ravel()
        scores = (w + c) / 2
        hits = []
        for (section, item), sc in zip(self.entries, scores):
            matched = K.match_score(item, query)      # length of longest keyword found
            if matched:
                sc += min(MAX_KEYWORD_BONUS, BONUS_PER_CHAR * matched)
            if section_hint and section == section_hint:
                sc *= INTENT_BOOST
            hits.append(Hit(section, item, float(sc)))
        return sorted(hits, key=lambda h: h.score, reverse=True)


def select(hits: list[Hit]) -> list[Hit]:
    """Keep the best fact and every fact scoring close to it."""
    if not hits or hits[0].score < MIN_SCORE:
        return []
    top = hits[0].score
    return [h for h in hits if h.score >= RELATIVE_CUTOFF * top]


_SPLIT = re.compile(r"\s*(?:\band\b|\baur\b|&|,|\?)\s*", re.I)


def split_question(text: str) -> list[str]:
    """'when does school start and end' -> ['when does school start', 'end'].
    Only splits when each part still has a meaningful word left."""
    parts = [p for p in _SPLIT.split(text) if p and clean(p)]
    return parts if len(parts) > 1 else [text]
