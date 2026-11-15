"""Local intent classifier. It only picks a category; it never writes answers.
Used (a) for conversation context in both modes and (b) as the router for the
offline fallback."""
import json
import re
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import FeatureUnion, Pipeline

from .config import CONFIDENCE_THRESHOLD, DATA_DIR

UNKNOWN = "unknown"


# "school" is in almost every question, so it carries no information about the
# topic (same reason it is a stop word in retriever.py).
DOMAIN_STOP_WORDS = {"school", "schools"}


def normalize(text: str) -> str:
    text = re.sub(r"[^a-z0-9\u0900-\u097f\s]", " ", text.lower())
    return " ".join(w for w in text.split() if w not in DOMAIN_STOP_WORDS)


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("features", FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ])),
        ("clf", LogisticRegression(C=20, max_iter=2000)),
    ])


TRAINING_FILES = ["intents.json", "synthetic_train.json", "team_questions.json"]


def load_examples(paths: list[Path] | None = None) -> tuple[list[str], list[str]]:
    """Training questions: starter set + synthetic examples + the teammates' questions."""
    paths = paths or [DATA_DIR / f for f in TRAINING_FILES]
    X, y = [], []
    for path in paths:
        if not Path(path).exists():
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for intent, examples in data.items():
            if intent.startswith("_"):      # metadata such as "_note"
                continue
            for e in examples:
                X.append(normalize(e))
                y.append(intent)
    return X, y


class IntentClassifier:
    def __init__(self, example_files: list[Path] | None = None, threshold: float = CONFIDENCE_THRESHOLD):
        self.threshold = threshold
        X, y = load_examples(example_files)
        self.pipeline = build_pipeline().fit(X, y)

    @classmethod
    def from_examples(cls, questions: list[str], intents: list[str],
                      threshold: float = CONFIDENCE_THRESHOLD) -> "IntentClassifier":
        """Train on an explicit list of (question, intent) pairs, e.g. one cross-validation fold."""
        obj = cls.__new__(cls)
        obj.threshold = threshold
        obj.pipeline = build_pipeline().fit([normalize(q) for q in questions], intents)
        return obj

    def predict(self, text: str) -> tuple[str, float]:
        """Returns (intent, confidence). Intent is 'unknown' below threshold."""
        probs = self.pipeline.predict_proba([normalize(text)])[0]
        best = probs.argmax()
        conf = float(probs[best])
        intent = str(self.pipeline.classes_[best])
        return (intent, conf) if conf >= self.threshold else (UNKNOWN, conf)
