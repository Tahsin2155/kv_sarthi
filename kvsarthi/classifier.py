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


def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\u0900-\u097f\s]", " ", text.lower()).strip()


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("features", FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True)),
        ])),
        ("clf", LogisticRegression(C=20, max_iter=2000)),
    ])


def load_examples(path: Path | None = None) -> tuple[list[str], list[str]]:
    with open(path or DATA_DIR / "intents.json", encoding="utf-8") as f:
        data = json.load(f)
    X, y = [], []
    for intent, examples in data.items():
        for e in examples:
            X.append(normalize(e))
            y.append(intent)
    return X, y


class IntentClassifier:
    def __init__(self, examples_path: Path | None = None, threshold: float = CONFIDENCE_THRESHOLD):
        self.threshold = threshold
        X, y = load_examples(examples_path)
        self.pipeline = build_pipeline().fit(X, y)

    def predict(self, text: str) -> tuple[str, float]:
        """Returns (intent, confidence). Intent is 'unknown' below threshold."""
        probs = self.pipeline.predict_proba([normalize(text)])[0]
        best = probs.argmax()
        conf = float(probs[best])
        intent = str(self.pipeline.classes_[best])
        return (intent, conf) if conf >= self.threshold else (UNKNOWN, conf)
