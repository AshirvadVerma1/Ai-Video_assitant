"""Thin wrapper around the google-genai SDK: client, retries, model fallback, embeddings."""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Iterator, Sequence

import numpy as np
from google import genai
from google.genai import errors, types

from . import config


class MissingKeyError(RuntimeError):
    """Raised when no Gemini API key is configured."""


_lock = threading.Lock()
_client: genai.Client | None = None
_client_key = ""
_active_model: str | None = None

RETRY_CODES = {429, 500, 502, 503, 504}


def get_client() -> genai.Client:
    global _client, _client_key
    key = config.get_api_key()
    if not key:
        raise MissingKeyError(
            "No Gemini API key found. Put GEMINI_API_KEY in the .env file "
            "or paste it in the sidebar. Free key: https://aistudio.google.com/apikey"
        )
    with _lock:
        if _client is None or key != _client_key:
            _client = genai.Client(api_key=key)
            _client_key = key
    return _client


def _with_retry(fn: Callable[[], Any], tries: int = 5) -> Any:
    delay = 2.0
    for attempt in range(tries):
        try:
            return fn()
        except errors.APIError as exc:
            if getattr(exc, "code", None) in RETRY_CODES and attempt < tries - 1:
                time.sleep(delay)
                delay = min(delay * 2, 30)
                continue
            raise


def _candidates() -> list[str]:
    seq = ([_active_model] if _active_model else []) + [config.model()] + config.FALLBACK_MODELS
    seen: set[str] = set()
    return [m for m in seq if m and not (m in seen or seen.add(m))]


def _gen_config(system: str | None, temperature: float | None, schema: Any | None):
    kwargs: dict[str, Any] = {}
    if system:
        kwargs["system_instruction"] = system
    if temperature is not None:
        kwargs["temperature"] = temperature
    if schema is not None:
        kwargs["response_mime_type"] = "application/json"
        kwargs["response_schema"] = schema
    return types.GenerateContentConfig(**kwargs)


def generate(contents: Any, *, system: str | None = None, temperature: float | None = None,
             schema: Any | None = None):
    """One-shot generation. Tries the configured model, then older fallbacks on 404."""
    global _active_model
    client = get_client()
    cfg = _gen_config(system, temperature, schema)
    last: Exception | None = None
    for name in _candidates():
        try:
            resp = _with_retry(lambda n=name: client.models.generate_content(
                model=n, contents=contents, config=cfg))
            _active_model = name
            return resp
        except errors.APIError as exc:
            if getattr(exc, "code", None) == 404:  # model not available for this key
                last = exc
                continue
            raise
    raise last or RuntimeError("No Gemini model available.")


def stream(contents: Any, *, system: str | None = None,
           temperature: float | None = None) -> Iterator[str]:
    """Streaming generation, yields text pieces as they arrive."""
    global _active_model
    client = get_client()
    cfg = _gen_config(system, temperature, None)
    last: Exception | None = None
    for name in _candidates():
        delay = 2.0
        for attempt in range(4):
            yielded = False
            try:
                for piece in client.models.generate_content_stream(
                        model=name, contents=contents, config=cfg):
                    if piece.text:
                        yielded = True
                        yield piece.text
                _active_model = name
                return
            except errors.APIError as exc:
                code = getattr(exc, "code", None)
                if yielded:
                    raise
                if code == 404:
                    last = exc
                    break  # try next model
                if code in RETRY_CODES and attempt < 3:
                    time.sleep(delay)
                    delay = min(delay * 2, 20)
                    continue
                raise
    raise last or RuntimeError("No Gemini model available.")


def embed(texts: Sequence[str], *, kind: str) -> np.ndarray:
    """Embed texts. kind is 'document' or 'query'. Returns L2-normalised float32 matrix."""
    client = get_client()
    model = config.embed_model()
    v2 = "embedding-2" in model  # newer model: task is given as a text prefix, not a parameter
    if v2:
        texts = [f"title: none | text: {t}" if kind == "document"
                 else f"task: question answering | query: {t}" for t in texts]
        cfg = None
    else:
        cfg = types.EmbedContentConfig(
            task_type="RETRIEVAL_DOCUMENT" if kind == "document" else "RETRIEVAL_QUERY")

    rows: list[list[float]] = []
    for i in range(0, len(texts), 50):
        batch = list(texts[i:i + 50])
        resp = _with_retry(lambda b=batch: client.models.embed_content(
            model=model, contents=b, config=cfg))
        rows.extend(e.values for e in resp.embeddings)
    arr = np.asarray(rows, dtype=np.float32)
    arr /= np.maximum(np.linalg.norm(arr, axis=1, keepdims=True), 1e-9)
    return arr


def describe_error(exc: BaseException) -> str:
    """Turn any exception into a short, human-friendly message."""
    if isinstance(exc, MissingKeyError):
        return str(exc)
    if isinstance(exc, errors.APIError):
        code = getattr(exc, "code", None)
        text = (getattr(exc, "message", "") or str(exc)).strip()
        if code == 429:
            return ("Gemini rate limit / free quota reached. Wait a minute and try again, "
                    "or use a shorter video (or a billing-enabled key).")
        if code in (401, 403) or "API key not valid" in text or "API_KEY_INVALID" in text:
            return "Gemini rejected the API key. Check GEMINI_API_KEY in .env (or the sidebar)."
        if code == 404:
            return ("The selected Gemini model isn't available for your key. "
                    "Change it under Advanced in the sidebar.")
        if code in (500, 502, 503, 504):
            return "Gemini is overloaded right now. Please try again in a moment."
        return f"Gemini error {code}: {text[:300]}"
    name = type(exc).__name__
    if name == "DownloadError":
        return ("Couldn't download that link (private, region-locked or blocked by the site). "
                "Download the video yourself and use 'Upload a file' instead.")
    return str(exc) or name
