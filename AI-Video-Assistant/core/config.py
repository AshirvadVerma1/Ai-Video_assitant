"""Central configuration. Values come from .env / environment variables."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Newest first. If the first one is not available for your key, the next is tried.
DEFAULT_MODEL = "gemini-3.7-flash"
FALLBACK_MODELS = ["gemini-3.6-flash", "gemini-3.5-flash", "gemini-2.5-flash"]
DEFAULT_EMBED_MODEL = "gemini-embedding-001"

_overrides: dict[str, object] = {}


def get_api_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()


def set_api_key(key: str) -> None:
    """Used by the UI when the key is pasted into the sidebar (lives only in this process)."""
    key = (key or "").strip()
    if key:
        os.environ["GEMINI_API_KEY"] = key


def model() -> str:
    return str(_overrides.get("model") or os.getenv("GEMINI_MODEL") or DEFAULT_MODEL)


def set_model(name: str) -> None:
    _overrides["model"] = (name or "").strip()


def embed_model() -> str:
    return os.getenv("GEMINI_EMBED_MODEL") or DEFAULT_EMBED_MODEL


def chunk_minutes() -> int:
    if "chunk_minutes" in _overrides:
        return int(_overrides["chunk_minutes"])  # type: ignore[arg-type]
    try:
        return max(2, int(os.getenv("CHUNK_MINUTES", "10")))
    except ValueError:
        return 10


def set_chunk_minutes(minutes: int) -> None:
    _overrides["chunk_minutes"] = int(minutes)


def workdir() -> Path:
    path = Path(os.getenv("WORK_DIR") or ROOT / "workspace")
    path.mkdir(parents=True, exist_ok=True)
    return path
