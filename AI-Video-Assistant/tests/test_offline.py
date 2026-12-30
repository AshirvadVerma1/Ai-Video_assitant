"""Offline tests: no API key or internet needed (Gemini calls are mocked).

Run:  python -m unittest discover -s tests -v
"""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import analyzer, config, gemini, media, rag, transcriber  # noqa: E402
from core.pipeline import run_pipeline  # noqa: E402
from core.report import build_markdown, fmt_duration  # noqa: E402


def fake_embed(texts, kind):
    out = np.zeros((len(texts), 64), dtype=np.float32)
    for i, t in enumerate(texts):
        for w in t.lower().split():
            out[i, int(hashlib.md5(w.encode()).hexdigest(), 16) % 64] += 1
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return out


def fake_generate(contents, *, system=None, temperature=None, schema=None):
    if schema is analyzer.Analysis:
        a = analyzer.Analysis(
            title="Sprint planning", kind="Meeting", tldr="Team planned the sprint.",
            summary_points=["Scope agreed", "Risks listed"], topics=["sprint", "scope"],
            action_items=[analyzer.ActionItem(task="Write the spec", owner="Asha", deadline="Friday")],
            key_decisions=["Ship on Monday"], open_questions=["Who owns QA?"],
            suggested_questions=["What was decided?"])
        return SimpleNamespace(parsed=a, text=a.model_dump_json())
    return SimpleNamespace(text="Speaker 1: We will ship on Monday.\n\nSpeaker 2: Asha writes the spec.")


def fake_stream(contents, *, system=None, temperature=None):
    yield from ["We ", "ship ", "on Monday."]


class MediaTests(unittest.TestCase):
    def test_split_real_audio(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "tone.wav"
            subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=25", str(src)], check=True)
            self.assertAlmostEqual(media.probe_duration(src), 25, delta=1)
            parts = media.split_audio(src, Path(d) / "out", 10)
            self.assertEqual(len(parts), 3)
            self.assertTrue(all(p.stat().st_size > 0 for p in parts))

    def test_is_url(self):
        self.assertTrue(media.is_url("https://youtu.be/x"))
        self.assertFalse(media.is_url(r"C:\videos\a.mp4"))


class RagTests(unittest.TestCase):
    def test_split_text(self):
        text = "\n\n".join(f"Paragraph {i}. " + "word " * 60 for i in range(10))
        chunks = rag.split_text(text)
        self.assertGreater(len(chunks), 3)
        self.assertTrue(all(len(c) < 1600 for c in chunks))

    def test_retrieval_semantic_and_keyword_fallback(self):
        text = ("The budget for marketing is fifty thousand dollars.\n\n"
                "Our servers will migrate to the new cloud region in March.\n\n"
                "Hiring two designers is the top priority next quarter.")
        with mock.patch.object(gemini, "embed", fake_embed):
            idx = rag.MeetingIndex.build(text, "t", "o")
        self.assertIsNotNone(idx.vectors)
        with mock.patch.object(gemini, "embed", fake_embed):
            top = idx.retrieve("when do servers migrate to cloud", k=1)
        self.assertIn("servers", top[0].text)

        with mock.patch.object(gemini, "embed", side_effect=RuntimeError("boom")):
            idx2 = rag.MeetingIndex.build(text, "t", "o")
            self.assertIsNone(idx2.vectors)
            top = idx2.retrieve("hiring designers priority", k=1)
        self.assertIn("designers", top[0].text)


class PipelineTests(unittest.TestCase):
    def test_full_pipeline_with_mocks(self):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.dict("os.environ", {"WORK_DIR": d}), \
                mock.patch.object(gemini, "generate", fake_generate), \
                mock.patch.object(gemini, "stream", fake_stream), \
                mock.patch.object(gemini, "embed", fake_embed):
            src = Path(d) / "tone.wav"
            subprocess.run([media.ffmpeg_exe(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                            "sine=frequency=300:duration=12", str(src)], check=True)
            config.set_chunk_minutes(2)
            steps = []
            r = run_pipeline(str(src), "hinglish", lambda s, m, f: steps.append(s))
            self.assertEqual(r.title, "Sprint planning")
            self.assertEqual(r.language_label, transcriber.LANGUAGE_MODES["auto_en"][0])
            self.assertEqual(r.action_items[0]["owner"], "Asha")
            self.assertIn("fetch", steps)
            self.assertEqual(steps[-1], "done")
            self.assertEqual(r.index.answer("what?"), "We ship on Monday.")
            md = build_markdown(r)
            self.assertIn("## Action items", md)
            self.assertIn("Write the spec", md)
            # temp job folder cleaned up
            self.assertEqual(list((Path(d) / "jobs").iterdir()), [])

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            media.prepare("/nope/not-here.mp4")

    def test_helpers(self):
        self.assertEqual(fmt_duration(0), "unknown")
        self.assertEqual(fmt_duration(42 * 60), "42 min")
        self.assertEqual(fmt_duration(3720), "1h 02m")
        self.assertIn("API key", gemini.describe_error(gemini.MissingKeyError("API key missing")))


if __name__ == "__main__":
    unittest.main()
