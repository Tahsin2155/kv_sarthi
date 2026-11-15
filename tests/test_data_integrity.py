"""Guards against train/test leakage and unhandled intent labels."""
import json
from pathlib import Path

from kvsarthi import crossval
from kvsarthi.classifier import load_examples, normalize

ROOT = Path(__file__).resolve().parent.parent


def _load(rel):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def test_my_dev_test_questions_are_not_in_training_data():
    X, _ = load_examples()
    training = set(X)
    leaked = [q for qs in _load("tests/test_questions.json").values() for q in qs
              if normalize(q) in training]
    assert not leaked, f"dev test questions found in training data: {leaked}"


def test_synthetic_examples_do_not_copy_teammate_questions():
    teammate = {normalize(q) for qs in _load("tests/team_questions_all.json").values() for q in qs}
    synthetic = _load("data/synthetic_train.json")
    copied = [q for k, qs in synthetic.items() if not k.startswith("_") for q in qs
              if normalize(q) in teammate]
    assert not copied, f"synthetic examples duplicate teammate questions: {copied}"


def test_every_trained_intent_has_a_reply():
    """An intent label without a handler in templates.respond would fall through to 'not sure'."""
    handled = {"greeting", "thanks", "goodbye", "about_bot", "out_of_scope", "contact",
               "timings", "subjects", "exams", "facilities", "rules"}
    assert set(load_examples()[1]) <= handled


def test_cross_validation_tests_every_question_exactly_once():
    items, _ = crossval.load_items()
    assert len(items) > 150
    for fold in range(crossval.K_FOLDS):
        train, val, test = crossval._split(items, fold, crossval.K_FOLDS)
        assert test and val and train
        ids = lambda xs: {id(i) for i in xs}      # noqa: E731
        assert not (ids(train) & ids(val)) and not (ids(train) & ids(test)) and not (ids(val) & ids(test))
        assert len(train) + len(val) + len(test) == len(items)
    assert sorted(i.fold for i in items)[0] == 0 and max(i.fold for i in items) == crossval.K_FOLDS - 1
