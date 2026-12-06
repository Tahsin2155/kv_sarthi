import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

# Fastest / cheapest current Gemini model. School Q&A over a small fact sheet
# does not need a big model. Override with KVSARTHI_MODEL in .env if needed.
DEFAULT_MODEL = "gemini-3.1-flash-lite"

# Below this classifier confidence, the offline bot says it is unsure.
CONFIDENCE_THRESHOLD = 0.30

# For short follow-ups ('and chemistry?'), if the classifier is less sure than
# this and we already have a topic, stay on the previous topic.
FOLLOWUP_CONFIDENCE = 0.60
MAX_INPUT_CHARS = 500

HISTORY_TURNS = 8        # past messages sent to Gemini (as a transcript in the input)
# Flash-Lite models take thinking_level instead of temperature/top_p/top_k.
# 'low' keeps answers fast; change here if needed.
THINKING_LEVEL = "low"
GEMINI_TIMEOUT_MS = 8_000
GEMINI_ATTEMPTS = 2         # total tries per question (SDK retries timeouts / 5xx once)


def model_name() -> str:
    return os.getenv("KVSARTHI_MODEL", DEFAULT_MODEL)


def api_key() -> str | None:
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
