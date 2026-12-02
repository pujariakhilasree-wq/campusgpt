"""Application settings, loaded once and shared by the whole project."""

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# Where files and the database are stored
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = DATA_DIR / "campusgpt.db"

DATA_DIR.mkdir(exist_ok=True)
UPLOAD_DIR.mkdir(exist_ok=True)

# Claude settings (the key is optional while you are building)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "").strip()
CLAUDE_MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")

# Safety limits
MAX_UPLOAD_MB = 10
MAX_MESSAGE_CHARS = 2000


def has_api_key() -> bool:
    """Return True if an API key is configured."""
    return bool(ANTHROPIC_API_KEY)

# On a public deployment, give every visitor a private chat history
PUBLIC_MODE = os.getenv("PUBLIC_MODE", "").strip().lower() in ("1", "true", "yes")