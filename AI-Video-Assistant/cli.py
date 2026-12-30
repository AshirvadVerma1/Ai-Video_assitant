"""Command-line version:  python cli.py <youtube-url-or-file> [--language auto_en|english|original]"""
from __future__ import annotations

import argparse

from core import config, gemini
from core.pipeline import run_pipeline
from core.report import build_markdown


def main() -> None:
    p = argparse.ArgumentParser(description="AI Video Assistant (Gemini)")
    p.add_argument("source", nargs="?", help="YouTube URL or path to a video/audio file")
    p.add_argument("--language", default="auto_en", help="auto_en | english | original  (hinglish = auto_en)")
    p.add_argument("--save", metavar="FILE.md", help="Save the notes + transcript as Markdown")
    p.add_argument("--no-chat", action="store_true", help="Skip the interactive Q&A")
    args = p.parse_args()

    if not config.get_api_key():
        raise SystemExit("Set GEMINI_API_KEY in .env first (free key: https://aistudio.google.com/apikey)")
    source = args.source or input("YouTube URL or file path: ").strip()

    def progress(stage: str, msg: str, frac: float) -> None:
        print(f"[{frac:>4.0%}] {msg}")

    try:
        r = run_pipeline(source, args.language, progress)
    except Exception as exc:
        raise SystemExit(f"\nError: {gemini.describe_error(exc)}")

    print("\n" + "=" * 64)
    print(r.title, f"({r.kind})")
    print("=" * 64)
    print("\n" + r.tldr)
    print("\nSUMMARY")
    for pt in r.summary_points:
        print(" -", pt)
    print("\nACTION ITEMS")
    for a in r.action_items or [{"task": "None found", "owner": "", "deadline": ""}]:
        print(f" - {a['task']}  [{a['owner']} / {a['deadline']}]")
    print("\nKEY DECISIONS")
    for d in r.key_decisions or ["None found"]:
        print(" -", d)
    print("\nOPEN QUESTIONS")
    for q in r.open_questions or ["None found"]:
        print(" -", q)

    if args.save:
        with open(args.save, "w", encoding="utf-8") as fh:
            fh.write(build_markdown(r))
        print(f"\nSaved to {args.save}")

    if args.no_chat:
        return
    print("\nAsk questions about the recording (type 'exit' to quit)\n")
    history: list[dict] = []
    while True:
        q = input("You: ").strip()
        if q.lower() in {"exit", "quit", "q"}:
            break
        if not q:
            continue
        print("Assistant: ", end="", flush=True)
        reply = ""
        for piece in r.index.stream_answer(q, history):
            print(piece, end="", flush=True)
            reply += piece
        print("\n")
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": reply}]


if __name__ == "__main__":
    main()
