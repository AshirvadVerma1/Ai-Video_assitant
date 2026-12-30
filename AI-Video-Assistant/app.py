"""AI Video Assistant -- Streamlit UI (powered by Gemini)."""
from __future__ import annotations

import html
import re
import shutil
import uuid
from pathlib import Path

import streamlit as st

from core import config, gemini
from core.pipeline import Result, run_pipeline
from core.report import build_markdown, fmt_duration
from core.transcriber import LANGUAGE_MODES
from ui.styles import CSS

st.set_page_config(page_title="AI Video Assistant", page_icon="🎞️", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown(CSS, unsafe_allow_html=True)

# Key that came from .env / environment (before anything is typed in the sidebar)
if "env_key" not in st.session_state:
    st.session_state.env_key = bool(config.get_api_key())

for key, default in {"result": None, "chat": [], "error": None}.items():
    st.session_state.setdefault(key, default)

E = html.escape


def reset() -> None:
    st.session_state.result = None
    st.session_state.chat = []
    st.session_state.error = None


# ─────────────────────────────── sidebar ───────────────────────────────
with st.sidebar:
    st.markdown('<div class="brand">AI Video<br>Assistant</div>'
                '<div class="brand-sub">Transcribe, summarise, ask questions. Powered by Gemini.</div>',
                unsafe_allow_html=True)

    if st.session_state.env_key:
        st.success("Gemini API key loaded from .env")
    else:
        typed = st.text_input("Gemini API key", type="password", key="ui_key",
                              placeholder="Paste your key here")
        config.set_api_key(typed)
        if config.get_api_key():
            st.success("Key set for this session")
        else:
            st.markdown("Get a free key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey)")

    with st.expander("Advanced"):
        config.set_model(st.text_input("Gemini model", value=config.model()))
        config.set_chunk_minutes(st.slider("Audio part length (minutes)", 5, 20, config.chunk_minutes(),
                                           help="Long videos are transcribed in parts of this size."))

    if st.session_state.result:
        st.divider()
        st.button("Start a new analysis", on_click=reset, use_container_width=True)


# ─────────────────────────────── helpers ───────────────────────────────
def friendly(exc: BaseException) -> str:
    return gemini.describe_error(exc)


def run_analysis(source: str, language: str, cleanup: Path | None = None) -> None:
    st.session_state.error = None
    try:
        with st.status("Starting…", expanded=True) as status:
            bar = st.progress(0.0)

            def on_progress(stage: str, msg: str, frac: float) -> None:
                bar.progress(min(max(frac, 0.0), 1.0), text=msg)
                status.update(label=msg)

            result = run_pipeline(source, language, on_progress)
            status.update(label="Done", state="complete", expanded=False)
        st.session_state.result = result
        st.session_state.chat = []
    except Exception as exc:  # shown in the page, not a crash
        st.session_state.error = friendly(exc)
    finally:
        if cleanup:
            shutil.rmtree(cleanup, ignore_errors=True)
    st.rerun()


def download_button(label: str, data: str, file_name: str, mime: str) -> None:
    try:
        st.download_button(label, data, file_name, mime, on_click="ignore", use_container_width=True)
    except TypeError:  # older Streamlit
        st.download_button(label, data, file_name, mime, use_container_width=True)


# ─────────────────────────────── landing ───────────────────────────────
def landing() -> None:
    st.markdown(
        '<div class="hero"><h1>Paste a video.<br>Get the notes.</h1>'
        '<p>Drop in a YouTube link or a recording. You get a transcript, a summary, '
        'the action items and decisions, and a chat that answers questions about it.</p></div>',
        unsafe_allow_html=True)

    with st.container(border=True):
        kind = st.radio("Source", ["YouTube link", "Upload a file", "File on this computer"],
                        horizontal=True, label_visibility="collapsed")
        source, upload = "", None
        if kind == "YouTube link":
            source = st.text_input("Video link", placeholder="https://www.youtube.com/watch?v=…",
                                   label_visibility="collapsed").strip()
        elif kind == "Upload a file":
            upload = st.file_uploader(
                "Recording", label_visibility="collapsed",
                type=["mp4", "mkv", "mov", "webm", "avi", "mp3", "wav", "m4a", "aac", "ogg", "flac"])
        else:
            source = st.text_input("File path", placeholder=r"C:\Users\you\Videos\lecture.mp4",
                                   label_visibility="collapsed").strip()

        c1, c2 = st.columns([3, 1.4], vertical_alignment="bottom")
        with c1:
            language = st.selectbox("Language spoken in the recording", list(LANGUAGE_MODES),
                                    format_func=lambda k: LANGUAGE_MODES[k][0],
                                    help="Hindi and Hinglish work too. Pick the first option if unsure.")
        with c2:
            go = st.button("Analyse", type="primary", use_container_width=True)

    if st.session_state.error:
        st.error(st.session_state.error)

    if go:
        if not config.get_api_key():
            st.session_state.error = "Add your Gemini API key in the sidebar first."
            st.rerun()
        if upload is not None:
            folder = config.workdir() / "uploads" / uuid.uuid4().hex[:8]
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / re.sub(r"[^\w.\- ]", "_", upload.name)
            path.write_bytes(upload.getbuffer())
            run_analysis(str(path), language, cleanup=folder)
        elif source:
            run_analysis(source, language)
        else:
            st.warning("Add a link, upload a file or enter a file path first.")


# ─────────────────────────────── results ───────────────────────────────
def meta_html(r: Result) -> str:
    items = [(fmt_duration(r.duration), "long"), (f"{len(r.transcript.split()):,}", "words"),
             (r.kind, ""), (r.language_label, "")]
    return '<div class="meta">' + "".join(
        f"<div><b>{E(v)}</b><span>{E(u)}</span></div>" for v, u in items if v) + "</div>"


def tab_summary(r: Result) -> None:
    st.markdown(f'<p class="lede">{E(r.tldr)}</p>', unsafe_allow_html=True)
    st.markdown("\n".join(f"- {p}" for p in r.summary_points))
    if r.topics:
        st.markdown("".join(f'<span class="pill">{E(t)}</span>' for t in r.topics),
                    unsafe_allow_html=True)


def tab_actions(r: Result) -> None:
    if not r.action_items:
        st.markdown('<div class="empty">No action items in this recording.</div>', unsafe_allow_html=True)
        return
    rows = "".join(
        f'<div class="todo"><div class="task"><span>{E(a["task"])}</span></div>'
        f'<div class="who"><b>{E(a["owner"])}</b><br>{E(a["deadline"])}</div></div>'
        for a in r.action_items)
    st.markdown(rows, unsafe_allow_html=True)


def tab_decisions(r: Result) -> None:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("Key decisions")
        if r.key_decisions:
            st.markdown("\n".join(f"{i}. {d}" for i, d in enumerate(r.key_decisions, 1)))
        else:
            st.markdown('<div class="empty">Nothing found.</div>', unsafe_allow_html=True)
    with right:
        st.subheader("Open questions")
        if r.open_questions:
            st.markdown("\n".join(f"{i}. {q}" for i, q in enumerate(r.open_questions, 1)))
        else:
            st.markdown('<div class="empty">Nothing found.</div>', unsafe_allow_html=True)


@st.fragment
def tab_transcript(r: Result) -> None:
    q = st.text_input("Search the transcript", placeholder="Search the transcript",
                      label_visibility="collapsed").strip()
    paras = [p for p in r.transcript.split("\n\n") if p.strip()]
    if q:
        paras = [p for p in paras if q.lower() in p.lower()]
        st.caption(f"{len(paras)} matching paragraph{'s' if len(paras) != 1 else ''}")
    body = []
    for p in paras:
        safe = E(p)
        if q:
            safe = re.sub(re.escape(E(q)), lambda m: f"<mark>{m.group(0)}</mark>", safe, flags=re.I)
        body.append(f"<p>{safe}</p>")
    st.markdown(f'<div class="transcript">{"".join(body) or "<p>No matches.</p>"}</div>',
                unsafe_allow_html=True)


@st.fragment
def tab_chat(r: Result) -> None:
    history = st.session_state.chat

    for m in history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander("Where this came from"):
                    for s in m["sources"]:
                        st.caption(s)

    asked = None
    slot = st.empty()  # holds the suggestion buttons until the first question is asked
    if not history:
        with slot.container():
            st.markdown('<div class="chat-empty">Ask anything about this recording. Answers come from '
                        'the transcript only.</div>', unsafe_allow_html=True)
            cols = st.columns(2)
            for i, s in enumerate(r.suggested_questions):
                if cols[i % 2].button(s, key=f"sq{i}", use_container_width=True):
                    asked = s

    asked = st.chat_input("Ask about this video…") or asked
    if not asked:
        return
    slot.empty()

    with st.chat_message("user"):
        st.markdown(asked)
    with st.chat_message("assistant"):
        found: list = []
        try:
            answer = st.write_stream(r.index.stream_answer(asked, history, on_sources=found.extend))
        except Exception as exc:
            st.error(friendly(exc))
            return
    history.append({"role": "user", "content": asked})
    history.append({"role": "assistant", "content": answer,
                    "sources": [c.text[:400] + ("…" if len(c.text) > 400 else "") for c in found]})


def results(r: Result) -> None:
    top, side = st.columns([4, 1.2], vertical_alignment="bottom")
    with top:
        st.markdown(f'<h1 class="title">{E(r.title)}</h1>', unsafe_allow_html=True)
    with side:
        st.button("New analysis", on_click=reset, use_container_width=True)
    st.markdown(meta_html(r), unsafe_allow_html=True)

    tabs = st.tabs(["Summary", f"Action items ({len(r.action_items)})", "Decisions & questions",
                    "Transcript", "Ask the video"])
    with tabs[0]:
        tab_summary(r)
    with tabs[1]:
        tab_actions(r)
    with tabs[2]:
        tab_decisions(r)
    with tabs[3]:
        tab_transcript(r)
    with tabs[4]:
        tab_chat(r)

    st.divider()
    d1, d2, _ = st.columns([1.2, 1.2, 2.6])
    with d1:
        download_button("Download notes (.md)", build_markdown(r), "notes.md", "text/markdown")
    with d2:
        download_button("Download transcript (.txt)", r.transcript, "transcript.txt", "text/plain")
    st.caption(f"Analysed in {fmt_duration(r.elapsed)} with {r.model}.")


if st.session_state.result:
    results(st.session_state.result)
else:
    landing()
