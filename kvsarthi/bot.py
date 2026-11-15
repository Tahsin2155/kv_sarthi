import re
from dataclasses import dataclass

from . import config, entities, knowledge, templates
from .classifier import UNKNOWN, IntentClassifier
from .retriever import Retriever
from .gemini_client import GeminiClient, GeminiUnavailable
from .state import ChatState

FOLLOWUP_START = re.compile(r"^(and|also|what about|how about|aur|phir|ya|then)\b", re.I)


@dataclass
class Reply:
    text: str
    mode: str          # "online" (Gemini) or "offline" (classifier + templates)
    intent: str
    confidence: float
    note: str = ""     # why we went offline, if we did


def is_followup(message: str) -> bool:
    return len(message.split()) <= 5 or bool(FOLLOWUP_START.match(message.strip()))


class KVSarthi:
    def __init__(self, kb: dict | None = None, classifier: IntentClassifier | None = None,
                 gemini: GeminiClient | None = None, force_offline: bool = False):
        self.kb = kb or knowledge.load()
        self.classifier = classifier or IntentClassifier()
        self.gemini = gemini or GeminiClient()
        self.force_offline = force_offline
        self.followup_confidence = config.FOLLOWUP_CONFIDENCE
        self.facts = knowledge.to_prompt_text(self.kb)
        self.retriever = Retriever(self.kb)

    def reply(self, message: str, state: ChatState, force_offline: bool | None = None) -> Reply:
        force = self.force_offline if force_offline is None else force_offline
        message = message.strip()[: config.MAX_INPUT_CHARS]
        if not message:
            return Reply("Please type a question.", "offline", UNKNOWN, 0.0)

        # 1. context is updated first, in BOTH modes
        state.update_entities(entities.extract(message))
        intent, conf = self.classifier.predict(message)
        if (state.last_intent and is_followup(message)
                and (intent == UNKNOWN or conf < self.followup_confidence)):
            intent = state.last_intent          # "and chemistry?" -> same topic
        context = state.summary()

        # 2. try Gemini with the whole knowledge base
        text, mode, note = None, "offline", ""
        if force:
            note = "offline mode forced"
        else:
            try:
                text = self.gemini.ask(message, state.history, self.facts, context)
                mode = "online"
            except GeminiUnavailable as e:
                note = str(e)

        # 3. offline fallback: classifier route + templates
        if text is None:
            text = templates.respond(intent, message, state, self.kb, self.retriever)

        # 4. remember the turn (offline templates already set last_intent themselves)
        if mode == "online" and intent in templates.CONTENT_INTENTS:
            state.last_intent = intent
        state.add("user", message)
        state.add("assistant", text)
        return Reply(text, mode, intent, conf, note)
