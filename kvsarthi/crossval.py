"""Cross-validation on the teammates' questions.

Why: we only have about 200 human-written questions. One fixed 15% test set
(about 30 questions) would be too noisy, so every question is used for testing
exactly once, in a rotating 6-fold scheme:

    fold i = TEST, fold i+1 = VALIDATION, the other 4 folds = TRAIN
    (about 67% train / 17% validation / 17% test, close to the usual 70/15/15)

Per round:
  1. train the intent classifier on the TRAIN folds (+ starter/synthetic data)
  2. use VALIDATION to pick the two settings we tune
       - classifier confidence threshold
       - follow-up confidence
  3. retrain on TRAIN + VALIDATION and score the TEST fold once.

Two scores per question (offline bot, real knowledge base):
  intent : did the classifier pick the topic's intent?
  answer : does the reply contain a fact the topic expects?
"""
import json
import statistics
from dataclasses import dataclass
from pathlib import Path

from . import config
from .bot import KVSarthi
from .classifier import IntentClassifier, load_examples, normalize
from .state import ChatState

ROOT = Path(__file__).resolve().parent.parent
K_FOLDS = 6
THRESHOLD_GRID = [0.20, 0.30, 0.40, 0.50]
FOLLOWUP_GRID = [0.50, 0.60, 0.70]


@dataclass
class Item:
    topic: str
    question: str
    fold: int


def load_items(k: int = K_FOLDS) -> tuple[list[Item], dict]:
    """Teammates' questions (minus those already in the starter set), with a fixed fold id.
    Fold = position inside its topic modulo k, so every topic is spread over all folds."""
    topics = json.loads((ROOT / "tests/team_topics.json").read_text(encoding="utf-8"))
    all_q = json.loads((ROOT / "tests/team_questions_all.json").read_text(encoding="utf-8"))
    starter = json.loads((ROOT / "data/intents.json").read_text(encoding="utf-8"))
    known = {normalize(q) for qs in starter.values() for q in qs}
    items = []
    for topic, questions in all_q.items():
        fresh = [q for q in questions if normalize(q) not in known]
        items += [Item(topic, q, i % k) for i, q in enumerate(fresh)]
    return items, topics


def base_examples(use_starter: bool, use_synthetic: bool) -> tuple[list[str], list[str]]:
    files = []
    if use_starter:
        files.append(ROOT / "data/intents.json")
    if use_synthetic:
        files.append(ROOT / "data/synthetic_train.json")
    return load_examples(files)


def team_examples(items: list[Item], topics: dict) -> tuple[list[str], list[str]]:
    return [i.question for i in items], [topics[i.topic]["intent"] for i in items]


def score(bot: KVSarthi, items: list[Item], topics: dict) -> list[tuple[Item, bool, bool, str]]:
    rows = []
    for it in items:
        info = topics[it.topic]
        reply = bot.reply(it.question, ChatState())
        rows.append((it, reply.intent == info["intent"],
                     any(m in reply.text for m in info["expect"]), reply.intent))
    return rows


def accuracy(rows) -> tuple[float, float]:
    n = len(rows) or 1
    return sum(r[1] for r in rows) / n, sum(r[2] for r in rows) / n


def _split(items: list[Item], fold: int, k: int):
    test = [i for i in items if i.fold == fold]
    val = [i for i in items if i.fold == (fold + 1) % k]
    train = [i for i in items if i.fold not in (fold, (fold + 1) % k)]
    return train, val, test


def _fit(base: tuple, team: tuple, threshold: float) -> IntentClassifier:
    return IntentClassifier.from_examples(base[0] + team[0], base[1] + team[1], threshold)


def run(k: int = K_FOLDS) -> dict:
    items, topics = load_items(k)
    bot = KVSarthi(force_offline=True)
    results = {"n": len(items), "k": k, "configs": {}, "folds": [], "misses": [], "per_topic": {}}

    # A and B do not learn from the teammates' questions, so they only need scoring.
    for name, (use_starter, use_synth) in {"A: starter set only": (True, False),
                                           "B: starter + synthetic": (True, True)}.items():
        X, y = base_examples(use_starter, use_synth)
        clf = IntentClassifier.from_examples(X, y)
        bot.classifier, bot.followup_confidence = clf, config.FOLLOWUP_CONFIDENCE
        per_fold = [accuracy(score(bot, [i for i in items if i.fold == f], topics)) for f in range(k)]
        results["configs"][name] = per_fold

    # C: learns from the other folds (final design), with and without tuning.
    base = base_examples(True, True)
    default_folds, tuned_folds = [], []
    for f in range(k):
        train, val, test = _split(items, f, k)

        # ---- tune on validation (classifier trained on TRAIN only)
        clf = _fit(base, team_examples(train, topics), config.CONFIDENCE_THRESHOLD)
        bot.classifier = clf
        best = None
        for thr in THRESHOLD_GRID:
            for fu in FOLLOWUP_GRID:
                clf.threshold, bot.followup_confidence = thr, fu
                i_acc, a_acc = accuracy(score(bot, val, topics))
                dist = abs(thr - config.CONFIDENCE_THRESHOLD) + abs(fu - config.FOLLOWUP_CONFIDENCE)
                key = (a_acc + i_acc, -dist)            # ties -> prefer the current defaults
                if best is None or key > best[0]:
                    best = (key, thr, fu, a_acc, i_acc)
        _, thr, fu, val_ans, val_int = best

        # ---- final fit on TRAIN + VALIDATION, score the untouched TEST fold
        clf = _fit(base, team_examples(train + val, topics), config.CONFIDENCE_THRESHOLD)
        bot.classifier = clf
        bot.followup_confidence = config.FOLLOWUP_CONFIDENCE
        rows_default = score(bot, test, topics)
        clf.threshold, bot.followup_confidence = thr, fu
        rows_tuned = score(bot, test, topics)

        default_folds.append(accuracy(rows_default))
        tuned_folds.append(accuracy(rows_tuned))
        results["folds"].append({"fold": f, "n_test": len(test), "threshold": thr, "followup": fu,
                                 "val_intent": val_int, "val_answer": val_ans,
                                 "test_default": accuracy(rows_default), "test_tuned": accuracy(rows_tuned)})
        for it, i_ok, a_ok, got in rows_default:
            row = results["per_topic"].setdefault(it.topic, [0, 0, 0])
            row[0] += 1
            row[1] += i_ok
            row[2] += a_ok
            if not (i_ok and a_ok):
                results["misses"].append((it.topic, it.question, got, i_ok, a_ok))

    results["configs"]["C: starter + synthetic + teammates (final)"] = default_folds
    results["configs"]["C + tuned thresholds"] = tuned_folds
    results["topics"] = topics
    return results


def mean_std(values: list[float]) -> tuple[float, float]:
    return statistics.mean(values), (statistics.pstdev(values) if len(values) > 1 else 0.0)


def to_markdown(res: dict) -> str:
    k, n = res["k"], res["n"]
    L = ["# Cross-validation on the teammates' questions", "",
         f"{n} questions, {k} folds (about 67% train / 17% validation / 17% test per round). "
         "Every question is tested exactly once. Numbers are mean ± standard deviation over the folds.", "",
         "| Training data | Intent correct | Answer correct (offline) |", "|---|---|---|"]
    for name, folds in res["configs"].items():
        mi, si = mean_std([f[0] for f in folds])
        ma, sa = mean_std([f[1] for f in folds])
        L.append(f"| {name} | {mi:.1%} ± {si:.1%} | {ma:.1%} ± {sa:.1%} |")
    L += ["", "## Tuning on the validation fold", "",
          "| Fold | Test n | Chosen confidence threshold | Chosen follow-up confidence | Test intent (default / tuned) | Test answer (default / tuned) |",
          "|---|---|---|---|---|---|"]
    for f in res["folds"]:
        L.append(f"| {f['fold']} | {f['n_test']} | {f['threshold']} | {f['followup']} | "
                 f"{f['test_default'][0]:.1%} / {f['test_tuned'][0]:.1%} | {f['test_default'][1]:.1%} / {f['test_tuned'][1]:.1%} |")
    L += ["", f"Defaults in config.py: confidence threshold {config.CONFIDENCE_THRESHOLD}, "
          f"follow-up confidence {config.FOLLOWUP_CONFIDENCE}.", "",
          "## Per topic (final design, all folds together)", "",
          "| Topic | n | Intent | Answer |", "|---|---|---|---|"]
    for t in sorted(res["per_topic"], key=int):
        cnt, i, a = res["per_topic"][t]
        L.append(f"| {t}. {res['topics'][t]['name']} | {cnt} | {i}/{cnt} ({i / cnt:.0%}) | {a}/{cnt} ({a / cnt:.0%}) |")
    L += ["", "## Questions the final design got wrong (intent or answer)", ""]
    L += [f'- topic {t}: "{q}" -> intent {got} (intent {"ok" if i_ok else "wrong"}, answer {"ok" if a_ok else "wrong"})'
          for t, q, got, i_ok, a_ok in res["misses"]] or ["- none"]
    return "\n".join(L)
