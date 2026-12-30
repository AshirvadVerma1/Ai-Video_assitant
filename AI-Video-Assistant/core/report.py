"""Export notes as Markdown / plain text."""
from __future__ import annotations


def fmt_duration(seconds: float) -> str:
    if not seconds:
        return "unknown"
    m = round(seconds / 60)
    if m < 1:
        return f"{int(seconds)} sec"
    if m < 60:
        return f"{m} min"
    return f"{m // 60}h {m % 60:02d}m"


def build_markdown(r) -> str:
    out = [f"# {r.title}", "",
           f"*{r.kind} · {fmt_duration(r.duration)} · {len(r.transcript.split()):,} words*", "",
           f"> {r.tldr}", "", "## Summary", ""]
    out += [f"- {p}" for p in r.summary_points]
    if r.topics:
        out += ["", "**Topics:** " + ", ".join(r.topics)]
    out += ["", "## Action items", ""]
    out += [f"- [ ] {a['task']} — *{a['owner']}*, due: {a['deadline']}" for a in r.action_items] \
        or ["_None found._"]
    out += ["", "## Key decisions", ""]
    out += [f"{i}. {d}" for i, d in enumerate(r.key_decisions, 1)] or ["_None found._"]
    out += ["", "## Open questions", ""]
    out += [f"{i}. {q}" for i, q in enumerate(r.open_questions, 1)] or ["_None found._"]
    out += ["", "---", "", "## Transcript", "", r.transcript, ""]
    return "\n".join(out)
