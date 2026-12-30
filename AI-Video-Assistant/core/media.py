"""Getting audio out of a YouTube link or a local video/audio file, split into chunks."""
from __future__ import annotations

import re
import shutil
import subprocess
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import config

ProgressFn = Callable[[str, str, float], None]


@dataclass
class Media:
    chunks: list[Path]
    duration: float          # seconds (0 if unknown)
    title_hint: str          # video title / file name
    job_dir: Path            # temporary folder, delete when done


def is_url(text: str) -> bool:
    return text.strip().lower().startswith(("http://", "https://"))


def ffmpeg_exe() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "FFmpeg not found. Run `pip install imageio-ffmpeg` or install FFmpeg and add it to PATH."
        ) from exc


def probe_duration(path: Path) -> float:
    """Read the duration from ffmpeg's banner (no ffprobe needed)."""
    proc = subprocess.run([ffmpeg_exe(), "-hide_banner", "-i", str(path)],
                          capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr)
    if not m:
        return 0.0
    h, mnt, s = m.groups()
    return int(h) * 3600 + int(mnt) * 60 + float(s)


def download_audio(url: str, dest: Path, on_progress: ProgressFn | None = None) -> tuple[Path, str, float]:
    import yt_dlp

    def hook(d: dict) -> None:
        if on_progress and d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total:
                frac = d.get("downloaded_bytes", 0) / total
                on_progress("fetch", f"Downloading audio… {frac:.0%}", 0.02 + 0.10 * frac)

    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(dest / "%(id)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "progress_hooks": [hook],
        "ffmpeg_location": ffmpeg_exe(),
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        downloads = info.get("requested_downloads") or []
        path = Path(downloads[0]["filepath"]) if downloads else Path(ydl.prepare_filename(info))
    return path, str(info.get("title") or ""), float(info.get("duration") or 0)


def split_audio(src: Path, out_dir: Path, chunk_seconds: int) -> list[Path]:
    """Convert anything FFmpeg understands to small mono MP3 pieces Gemini can take inline."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = out_dir / "part_%03d.mp3"
    cmd = [
        ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src), "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "libmp3lame", "-b:a", "48k",
        "-f", "segment", "-segment_time", str(chunk_seconds), "-reset_timestamps", "1",
        str(pattern),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="ignore")
    parts = sorted(out_dir.glob("part_*.mp3"))
    if proc.returncode != 0 or not parts:
        tail = (proc.stderr or "").strip().splitlines()[-3:]
        raise RuntimeError("Could not read audio from this file. " + " ".join(tail))
    return parts


def prepare(source: str, on_progress: ProgressFn | None = None) -> Media:
    """source = URL or path to a local file. Returns audio chunks ready for transcription."""
    emit = on_progress or (lambda *_: None)
    job_dir = config.workdir() / "jobs" / uuid.uuid4().hex[:10]
    job_dir.mkdir(parents=True, exist_ok=True)
    try:
        if is_url(source):
            emit("fetch", "Downloading audio…", 0.02)
            audio, title, duration = download_audio(source, job_dir, on_progress)
        else:
            audio = Path(source.strip().strip('"')).expanduser()
            if not audio.is_file():
                raise FileNotFoundError(f"File not found: {audio}")
            title, duration = audio.stem, 0.0

        emit("fetch", "Preparing audio…", 0.13)
        if not duration:
            duration = probe_duration(audio)
        chunks = split_audio(audio, job_dir / "chunks", config.chunk_minutes() * 60)
        emit("fetch", f"Audio ready · {len(chunks)} part{'s' if len(chunks) != 1 else ''}", 0.15)
        return Media(chunks=chunks, duration=duration, title_hint=title, job_dir=job_dir)
    except Exception:
        shutil.rmtree(job_dir, ignore_errors=True)
        raise
