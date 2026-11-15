"""Evaluate the offline parts and save real, reproducible numbers.

  python evaluate.py

1. Intent classifier on tests/test_questions.json
   -> accuracy, precision / recall / F1 per class, confusion matrix
   -> results/eval_classifier.md
2. Retrieval on tests/test_retrieval.json, compared with the old keyword
   (alias) method -> results/eval_retrieval.md

The test questions were written by the project team's AI assistant, so treat the
numbers as a development check. Add independent questions for the final report.
"""
import json
from pathlib import Path

from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

from kvsarthi import crossval, knowledge
from kvsarthi.classifier import IntentClassifier
from kvsarthi.retriever import CONTENT_SECTIONS, MIN_SCORE, Retriever


ROOT = Path(__file__).parent
RESULTS = ROOT / "results"


def load_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def save(name: str, text: str):
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / name).write_text(text, encoding="utf-8")


def evaluate_classifier() -> str:
    clf = IntentClassifier()
    y_true, y_pred, misses = [], [], []
    for intent, questions in load_json("tests/test_questions.json").items():
        for q in questions:
            pred, conf = clf.predict(q)
            y_true.append(intent)
            y_pred.append(pred)
            if pred != intent:
                misses.append((q, intent, pred, conf))

    labels = sorted(set(y_true) | set(y_pred))
    report = classification_report(y_true, y_pred, labels=labels, zero_division=0)
    cm = confusion_matrix(y_true, y_pred, labels=labels)

    lines = ["# Classifier evaluation", "",
             f"Test questions: {len(y_true)}  |  threshold: {clf.threshold}",
             f"Accuracy: {accuracy_score(y_true, y_pred):.3f}", "", "```", report, "```", "",
             "Confusion matrix (rows = true, cols = predicted):", "",
             "```", "labels: " + ", ".join(labels)]
    lines += [" ".join(f"{v:2d}" for v in row) for row in cm]
    lines += ["```", "", "Misclassified:", ""]
    lines += [f'- "{q}": expected {e}, got {p} ({c:.2f})' for q, e, p, c in misses] or ["- none"]
    return "\n".join(lines)


def evaluate_retrieval() -> str:
    kb = knowledge.load()
    retriever = Retriever(kb)
    items = [i for s in CONTENT_SECTIONS for i in kb[s]]
    cases = load_json("tests/test_retrieval.json")

    def keyword_baseline(q):
        """The old method: longest hand-written alias found in the question."""
        scored = sorted(((knowledge.match_score(i, q), i["name"]) for i in items), reverse=True)
        return [n for sc, n in scored if sc > 0]

    top1 = {"retrieval": 0, "keyword": 0}
    top3 = {"retrieval": 0, "keyword": 0}
    misses = []
    for c in cases:
        q, expected = c["q"], c["expected"]
        found = {"retrieval": [h.item["name"] for h in retriever.search(q)[:3]],
                 "keyword": keyword_baseline(q)[:3]}
        for method, names in found.items():
            top1[method] += bool(names) and names[0] == expected
            top3[method] += expected in names
        if not found["retrieval"] or found["retrieval"][0] != expected:
            misses.append((q, expected, found["retrieval"][:1] or ["-"], found["keyword"][:1] or ["-"]))

    n = len(cases)
    lines = ["# Retrieval evaluation", "", f"Questions: {n}  |  min score: {MIN_SCORE}", "",
             "| Method | Top-1 | Top-3 |", "|---|---|---|"]
    for method, label in (("keyword", "Old: hand-written keyword aliases"),
                          ("retrieval", "New: TF-IDF retrieval")):
        lines.append(f"| {label} | {top1[method]}/{n} ({top1[method] / n:.0%}) "
                     f"| {top3[method]}/{n} ({top3[method] / n:.0%}) |")
    lines += ["", "Misses (retrieval top-1):", ""]
    lines += [f'- "{q}": expected {e}, got {r[0]} (keyword method: {k[0]})'
              for q, e, r, k in misses] or ["- none"]
    return "\n".join(lines)


def evaluate_cross_validation() -> str:
    """6-fold cross-validation on the teammates' questions. See kvsarthi/crossval.py."""
    return crossval.to_markdown(crossval.run())


if __name__ == "__main__":
    for filename, text in (("eval_classifier.md", evaluate_classifier()),
                           ("eval_retrieval.md", evaluate_retrieval()),
                           ("eval_crossval.md", evaluate_cross_validation())):
        save(filename, text)
        print(text, "\n")
