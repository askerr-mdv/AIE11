"""Shared settings for AD Scout. Importing this file never needs an API key."""

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
INVENTORY_PATH = DATA_DIR / "directive_inventory.json"
RAW_DIR = DATA_DIR / "raw"
PASSAGES_PATH = DATA_DIR / "processed" / "passages.json"
VECTORS_PATH = DATA_DIR / "processed" / "vectors.json"
ENGINE_CONFIG_PATH = PROJECT_ROOT / "engine_configurations.json"
SYSTEM_PROMPT_PATH = PROJECT_ROOT / "system_prompt.md"

# Variables already set in the shell or by the host take priority over .env.
load_dotenv(PROJECT_ROOT / ".env", override=False)

CHAT_MODEL = os.getenv("CHAT_MODEL") or "gpt-6.2-sol"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL") or "text-embedding-3-small"

# Limits for one request, from architecture_decision.md.
MAX_TOOL_CALLS = 8  # includes the engine lookup
TIMEOUT_SECONDS = 90  # a hard stop; the A7 target is still 20 seconds

# Limits for the public page, so visitors can't run up the OpenAI bill.
FRONTEND_DIR = PROJECT_ROOT / "frontend"
MAX_QUESTION_CHARACTERS = 1000
MAX_QUESTIONS_PER_HOUR = int(os.getenv("MAX_QUESTIONS_PER_HOUR") or 60)
MAX_SESSIONS = 200


def require_openai_key() -> None:
    """Stop with a clear message before the first paid call."""
    if not os.getenv("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY is blank. Add it to the .env file in the Week 5 folder.")
