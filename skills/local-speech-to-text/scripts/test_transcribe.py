from __future__ import annotations

import importlib.util
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

SCRIPT = Path(__file__).with_name("transcribe.py")
SPEC = importlib.util.spec_from_file_location("transcribe", SCRIPT)
assert SPEC and SPEC.loader
transcribe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transcribe)


class TranscribeTests(unittest.TestCase):
    def test_audio_input_is_not_converted(self) -> None:
        path = Path("sample.wav")
        self.assertEqual(path, transcribe.extract_audio(path, Path("temp")))

    def test_default_output_uses_transcript_directory(self) -> None:
        self.assertEqual(transcribe.WORKSPACE / "creation" / "转写", transcribe.OUTPUT_ROOT)
        output = transcribe.default_output(Path("meeting.mp4"))
        self.assertEqual(transcribe.OUTPUT_ROOT / "meeting.txt", output)
        self.assertEqual(
            transcribe.OUTPUT_ROOT / "meeting.srt",
            transcribe.default_output(Path("meeting.mp4"), srt=True),
        )

    def test_write_transcript_rejects_empty_text(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "result.txt"
            transcribe.write_transcript(output, "  hello  ")
            self.assertEqual("hello\n", output.read_text(encoding="utf-8"))
            with self.assertRaises(RuntimeError):
                transcribe.write_transcript(output, "  ")

    def test_timestamp_groups_are_valid_srt(self) -> None:
        items = [
            SimpleNamespace(text="你", start_time=0.1, end_time=0.3),
            SimpleNamespace(text="好", start_time=0.3, end_time=0.5),
            SimpleNamespace(text="Hello", start_time=1.6, end_time=1.9),
            SimpleNamespace(text="world", start_time=1.9, end_time=2.2),
        ]
        cues = transcribe.group_time_stamps(items, "你好。Hello world!")
        self.assertEqual([(0.1, 0.5, "你好。"), (1.6, 2.2, "Hello world!")], cues)
        self.assertEqual("01:02:03,456", transcribe.format_srt_time(3723.456))


if __name__ == "__main__":
    unittest.main()
