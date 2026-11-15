"""Turn the teammates' topic-keyed questions into a training file keyed by intent.

  python tools/prepare_team_questions.py

Input : tests/team_questions_all.json  (topic id -> questions, written by teammates)
        tests/team_topics.json         (topic id -> name, intent, expected facts)
Output: data/team_questions.json       (intent -> questions)

Questions that already appear in data/intents.json are left out (no duplicates).
Evaluation does NOT use a fixed split: see kvsarthi/crossval.py (cross-validation).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from kvsarthi.classifier import normalize  # noqa: E402


def main():
    all_q = json.loads((ROOT / "tests/team_questions_all.json").read_text(encoding="utf-8"))
    topics = json.loads((ROOT / "tests/team_topics.json").read_text(encoding="utf-8"))
    base = json.loads((ROOT / "data/intents.json").read_text(encoding="utf-8"))
    known = {normalize(q) for qs in base.values() for q in qs}
    out = {}
    for topic, questions in all_q.items():
        for q in questions:
            if normalize(q) not in known:
                out.setdefault(topics[topic]["intent"], []).append(q)
    (ROOT / "data/team_questions.json").write_text(
        json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("questions written:", sum(map(len, out.values())))


if __name__ == "__main__":
    main()
