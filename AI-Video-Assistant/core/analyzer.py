"""Title, summary, action items, decisions and open questions in ONE Gemini call."""
from __future__ import annotations

import json

from pydantic import BaseModel, Field

from . import gemini


class ActionItem(BaseModel):
    task: str = Field(description="What needs to be done, one clear sentence")
    owner: str = Field(description="Who is responsible, or 'Not specified'")
    deadline: str = Field(description="Deadline if mentioned, or 'Not specified'")


class Analysis(BaseModel):
    title: str = Field(description="Short professional title, max 8 words")
    kind: str = Field(description="Type of recording: Meeting, Lecture, Tutorial, Interview, Podcast, Talk, or Other")
    tldr: str = Field(description="Two or three sentence overview")
    summary_points: list[str] = Field(description="5 to 10 key points in order, one sentence each")
    topics: list[str] = Field(description="3 to 6 short topic tags")
    action_items: list[ActionItem] = Field(description="Tasks to do. Empty list if none")
    key_decisions: list[str] = Field(description="Decisions made or firm conclusions reached. Empty list if none")
    open_questions: list[str] = Field(description="Unresolved questions or follow-ups. Empty list if none")
    suggested_questions: list[str] = Field(description="4 good questions a viewer could ask about this recording")


SYSTEM = """You are an expert note-taker. You receive the transcript of a recording
(meeting, lecture, tutorial, interview, talk...). Produce structured notes.

Be faithful to the transcript: never invent facts, names, owners or deadlines.
If the recording is not a meeting (e.g. a lecture or tutorial), adapt:
- action_items = things the speaker tells the viewer to do or try
- key_decisions = the main conclusions / recommendations
- open_questions = topics left unresolved or suggested for further study
Write everything in English, concise and professional."""

MAX_CHARS = 2_400_000  # stay well inside the context window


def analyze(transcript: str) -> Analysis:
    text = transcript if len(transcript) <= MAX_CHARS else transcript[:MAX_CHARS]
    resp = gemini.generate(f"TRANSCRIPT:\n\n{text}", system=SYSTEM, schema=Analysis)
    parsed = getattr(resp, "parsed", None)
    if isinstance(parsed, Analysis):
        return parsed
    return Analysis.model_validate(json.loads(resp.text))
