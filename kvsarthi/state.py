from dataclasses import dataclass, field

MAX_STORED_TURNS = 40   # Gemini only sees the last few (config.HISTORY_TURNS); no need to keep more


@dataclass
class ChatState:
    """Conversation memory shared by online AND offline mode, so if the
    connection drops mid-chat the offline bot continues with context."""
    history: list = field(default_factory=list)   # [(role, text)], role = user|assistant
    last_intent: str | None = None
    last_item: str | None = None
    class_level: str | None = None
    subject: str | None = None
    exam: str | None = None

    def add(self, role: str, text: str):
        self.history.append((role, text))
        del self.history[:-MAX_STORED_TURNS]

    def update_entities(self, ents: dict):
        for k in ("class_level", "subject", "exam"):
            if k in ents:
                setattr(self, k, ents[k])

    def summary(self) -> str:
        parts = []
        if self.class_level:
            parts.append(f"class {self.class_level}")
        if self.subject:
            parts.append(f"subject {self.subject}")
        if self.exam:
            parts.append(f"exam {self.exam}")
        if self.last_intent:
            parts.append(f"last topic {self.last_intent}")
        return ", ".join(parts)
