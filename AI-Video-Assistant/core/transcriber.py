"""Speech-to-text with Gemini (replaces local Whisper + Sarvam)."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Callable

from google.genai import types

from . import gemini

ProgressFn = Callable[[str, str, float], None]

# key -> (label shown in the UI, instruction given to the model)
LANGUAGE_MODES: dict[str, tuple[str, str]] = {
    "auto_en": (
        "Auto-detect, write in English",
        "The speech may be English, Hindi, Hinglish (Hindi-English mix) or another language. "
        "Detect it and write the transcript in clear natural English (translate where needed).",
    ),
    "english": (
        "English audio",
        "The speech is in English. Transcribe it verbatim in English.",
    ),
    "original": (
        "Keep the original language",
        "Transcribe in the language that is spoken, without translating. "
        "Write Hindi in Devanagari and keep English words in English.",
    ),
}
ALIASES = {"hinglish": "auto_en", "hindi": "auto_en", "auto": "auto_en"}


def normalise_mode(mode: str) -> str:
    mode = (mode or "auto_en").lower()
    mode = ALIASES.get(mode, mode)
    return mode if mode in LANGUAGE_MODES else "auto_en"


def _prompt(mode: str, part: int, total: int, prev_tail: str) -> str:
    lines = [
        "You are a professional transcriptionist.",
        LANGUAGE_MODES[mode][1],
        "",
        "Rules:",
        "- Transcribe everything that is said, in order. Do not summarise, skip, or comment.",
        "- Start a new paragraph (blank line) at each topic shift or speaker change.",
        "- If several people speak, prefix paragraphs with 'Speaker 1:', 'Speaker 2:' and keep the "
        "labels consistent. With one speaker, use no labels.",
        "- No timestamps. Mention non-speech only when meaningful, e.g. [music], [applause].",
        "- Output only the transcript text.",
    ]
    if total > 1:
        lines.append(f"\nThis audio is part {part} of {total} of one longer recording.")
        if prev_tail:
            lines.append("The previous part ended with: \"..." + prev_tail + "\" -- continue from there "
                         "without repeating it.")
    return "\n".join(lines)


def _clean(text: str) -> str:
    text = re.sub(r"^```[a-z]*\n|\n```$", "", text.strip())
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def transcribe_chunk(path: Path, mode: str, part: int, total: int, prev_tail: str = "") -> str:
    audio = types.Part.from_bytes(data=Path(path).read_bytes(), mime_type="audio/mp3")
    for attempt in range(2):
        resp = gemini.generate([audio, _prompt(mode, part, total, prev_tail)])
        text = _clean(resp.text or "")
        if text:
            return text
    # Silent / music-only part: keep going instead of failing the whole video.
    return ""


def transcribe_all(chunks: list[Path], mode: str = "auto_en",
                   on_progress: ProgressFn | None = None) -> str:
    mode = normalise_mode(mode)
    emit = on_progress or (lambda *_: None)
    pieces: list[str] = []
    total = len(chunks)
    for i, chunk in enumerate(chunks, start=1):
        emit("transcribe", f"Transcribing part {i} of {total}…", 0.15 + 0.60 * (i - 1) / total)
        tail = pieces[-1][-300:] if pieces else ""
        pieces.append(transcribe_chunk(chunk, mode, i, total, tail))
    emit("transcribe", "Transcription complete", 0.75)
    transcript = "\n\n".join(p for p in pieces if p)
    if not transcript.strip():
        raise RuntimeError("No speech could be recognised in this recording.")
    return transcript
