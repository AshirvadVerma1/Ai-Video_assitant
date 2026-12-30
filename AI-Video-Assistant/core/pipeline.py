"""End-to-end pipeline: source -> audio -> transcript -> notes -> chat index."""
from __future__ import annotations

import shutil
import time
from dataclasses import dataclass, field
from typing import Callable

from . import analyzer, config, media, rag, transcriber

ProgressFn = Callable[[str, str, float], None]


@dataclass
class Result:
    title: str
    kind: str
    tldr: str
    summary_points: list[str]
    topics: list[str]
    action_items: list[dict]
    key_decisions: list[str]
    open_questions: list[str]
    suggested_questions: list[str]
    transcript: str
    duration: float
    language_label: str
    model: str
    elapsed: float
    index: rag.MeetingIndex = field(repr=False)


def run_pipeline(source: str, language: str = "auto_en",
                 on_progress: ProgressFn | None = None) -> Result:
    emit = on_progress or (lambda *_: None)
    started = time.time()
    mode = transcriber.normalise_mode(language)

    m = media.prepare(source, emit)
    try:
        transcript = transcriber.transcribe_all(m.chunks, mode, emit)
    finally:
        shutil.rmtree(m.job_dir, ignore_errors=True)

    emit("analyse", "Writing summary, action items and decisions…", 0.80)
    a = analyzer.analyze(transcript)

    emit("index", "Preparing the chat…", 0.93)
    index = rag.MeetingIndex.build(transcript, a.title, a.tldr)

    emit("done", "Done", 1.0)
    return Result(
        title=a.title.strip() or m.title_hint or "Untitled recording",
        kind=a.kind.strip() or "Recording",
        tldr=a.tldr.strip(),
        summary_points=[p.strip() for p in a.summary_points if p.strip()],
        topics=[t.strip() for t in a.topics if t.strip()],
        action_items=[i.model_dump() for i in a.action_items],
        key_decisions=[d.strip() for d in a.key_decisions if d.strip()],
        open_questions=[q.strip() for q in a.open_questions if q.strip()],
        suggested_questions=[q.strip() for q in a.suggested_questions if q.strip()][:4],
        transcript=transcript,
        duration=m.duration,
        language_label=transcriber.LANGUAGE_MODES[mode][0],
        model=config.model(),
        elapsed=time.time() - started,
        index=index,
    )
