"""Chat with the recording: semantic search over the transcript + Gemini answers.

Falls back to keyword search if the embedding call fails, so chat always works.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Callable, Iterator

import numpy as np
from google.genai import types

from . import gemini

STOPWORDS = set("""a an and are as at be but by for from has have he her his i if in is it its me my of on
or our she so that the their them then there they this to was we were what when where which who why will
with you your about into over than can could should would do does did not no yes""".split())


@dataclass
class Chunk:
    index: int
    text: str


def split_text(text: str, size: int = 900, overlap: int = 120) -> list[str]:
    """Pack paragraphs (and sentences of very long paragraphs) into ~size character chunks."""
    units: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if len(para) <= size * 1.5:
            units.append(para)
        else:
            units.extend(s.strip() for s in re.split(r"(?<=[.!?।])\s+", para) if s.strip())

    chunks: list[str] = []
    buf = ""
    for unit in units:
        if buf and len(buf) + len(unit) + 1 > size:
            chunks.append(buf)
            buf = buf[-overlap:].split(" ", 1)[-1] + " " + unit if overlap else unit
        else:
            buf = f"{buf}\n{unit}".strip() if buf else unit
    if buf:
        chunks.append(buf)
    return chunks


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"\w+", text.lower()) if t not in STOPWORDS and len(t) > 1]


class MeetingIndex:
    def __init__(self, transcript: str, title: str = "", tldr: str = ""):
        self.title, self.tldr = title, tldr
        self.chunks = [Chunk(i, t) for i, t in enumerate(split_text(transcript))]
        self.vectors: np.ndarray | None = None
        self._df: Counter[str] = Counter()
        self._tf: list[Counter[str]] = []
        for c in self.chunks:
            toks = _tokens(c.text)
            self._tf.append(Counter(toks))
            self._df.update(set(toks))

    @classmethod
    def build(cls, transcript: str, title: str = "", tldr: str = "") -> "MeetingIndex":
        idx = cls(transcript, title, tldr)
        try:
            idx.vectors = gemini.embed([c.text for c in idx.chunks], kind="document")
        except Exception:
            idx.vectors = None  # keyword search will be used instead
        return idx

    # ── retrieval ────────────────────────────────────────────────────────────
    def _keyword_scores(self, query: str) -> np.ndarray:
        n = max(len(self.chunks), 1)
        q = _tokens(query)
        scores = np.zeros(len(self.chunks), dtype=np.float32)
        for i, tf in enumerate(self._tf):
            for t in q:
                if t in tf:
                    idf = math.log(1 + n / (1 + self._df[t]))
                    scores[i] += idf * (1 + math.log(tf[t]))
        return scores

    def retrieve(self, query: str, k: int = 5) -> list[Chunk]:
        if not self.chunks:
            return []
        scores = None
        if self.vectors is not None:
            try:
                scores = self.vectors @ gemini.embed([query], kind="query")[0]
            except Exception:
                scores = None
        if scores is None:
            scores = self._keyword_scores(query)
        top = np.argsort(-scores)[:k]
        # keep reading order so the model sees the story in sequence
        return [self.chunks[i] for i in sorted(top)]

    # ── answering ────────────────────────────────────────────────────────────
    def stream_answer(self, question: str, history: list[dict] | None = None,
                      on_sources: Callable[[list[Chunk]], None] | None = None) -> Iterator[str]:
        sources = self.retrieve(question)
        if on_sources:
            on_sources(sources)
        excerpts = "\n\n---\n\n".join(c.text for c in sources) or "(no transcript text)"
        system = (
            "You answer questions about one recording using ONLY the material provided: the overview "
            "and the transcript excerpts. If the answer isn't there, say you couldn't find it in the "
            "recording. Be concise and specific; name the speaker when it's known. "
            "Reply in the language the user asks in (Hinglish is fine)."
        )
        contents: list[types.Content] = []
        for m in (history or [])[-6:]:
            role = "user" if m["role"] == "user" else "model"
            contents.append(types.Content(role=role, parts=[types.Part(text=m["content"])]))
        contents.append(types.Content(role="user", parts=[types.Part(text=(
            f"Recording title: {self.title}\nOverview: {self.tldr}\n\n"
            f"Transcript excerpts:\n{excerpts}\n\nQuestion: {question}"))]))
        yield from gemini.stream(contents, system=system)

    def answer(self, question: str, history: list[dict] | None = None) -> str:
        return "".join(self.stream_answer(question, history))
