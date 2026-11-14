"""Shared test helpers."""
from kvsarthi import knowledge
from kvsarthi.gemini_client import GeminiUnavailable


class FakeGemini:
    """Stands in for GeminiClient. Records calls; can be told to fail."""
    configured = True

    def __init__(self, text=None, fail=False):
        self.text, self.fail, self.calls = text, fail, []

    def ask(self, message, history, facts, context):
        self.calls.append((message, list(history), facts, context))
        if self.fail:
            raise GeminiUnavailable("simulated outage")
        return self.text


def kb_with_lunch_and_closing():
    """Real knowledge base, with two timings overridden so tests don't depend on school data."""
    kb = knowledge.load()
    for item in kb["timings"]:
        if item["name"] == "Lunch break":
            item["details"] = "12:30 to 1:00 PM"
        if item["name"] == "School closing time":
            item["details"] = "2:30 PM"
    return kb


def full_kb():
    """Every fact filled with 'D:<name>', so tests can see which fact was chosen."""
    kb = knowledge.load()
    for section in knowledge.SECTIONS:
        for item in kb[section]:
            item["details"] = "D:" + item["name"]
    return kb
