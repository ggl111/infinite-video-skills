from __future__ import annotations

import argparse
import shutil
import subprocess
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = SKILL_ROOT / "models" / "Qwen3-ASR-1.7B"
ALIGNER_PATH = SKILL_ROOT / "models" / "Qwen3-ForcedAligner-0.6B"
LOCAL_FFMPEG = SKILL_ROOT.parent / "open-video-ffmpeg" / "runtime" / "bin" / "ffmpeg.exe"
FFMPEG_PATH = str(LOCAL_FFMPEG) if LOCAL_FFMPEG.is_file() else shutil.which("ffmpeg")
SKILLS_ROOT = SKILL_ROOT.parent
WORKSPACE = SKILLS_ROOT.parent.parent if SKILLS_ROOT.parent.name == ".agents" else SKILLS_ROOT.parent
OUTPUT_ROOT = WORKSPACE / "creation" / "转写"
VIDEO_SUFFIXES = {".avi", ".m4v", ".mkv", ".mov", ".mp4", ".webm"}
SENTENCE_END = set("。！？!?；;")


def default_output(input_path: Path, srt: bool = False) -> Path:
    return OUTPUT_ROOT / f"{input_path.stem}{'.srt' if srt else '.txt'}"


def extract_audio(input_path: Path, directory: Path) -> Path:
    if input_path.suffix.lower() not in VIDEO_SUFFIXES:
        return input_path
    if not FFMPEG_PATH:
        raise FileNotFoundError("FFmpeg must be on PATH or under open-video-ffmpeg/runtime/bin")
    audio_path = directory / f"{input_path.stem}.wav"
    subprocess.run(
        [
            FFMPEG_PATH,
            "-v",
            "error",
            "-y",
            "-i",
            str(input_path),
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            str(audio_path),
        ],
        check=True,
    )
    return audio_path


def write_transcript(path: Path, text: str) -> None:
    text = text.strip()
    if not text:
        raise RuntimeError("Qwen3-ASR returned an empty transcript")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8")


def format_srt_time(seconds: float) -> str:
    milliseconds = max(0, round(seconds * 1000))
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{milliseconds:03}"


def join_tokens(parts: list[str]) -> str:
    text = ""
    for raw in parts:
        token = raw.strip()
        if not token:
            continue
        if text and text[-1].isascii() and text[-1].isalnum() and token[0].isascii() and token[0].isalnum():
            text += " "
        text += token
    return text


def restore_punctuation(parts: list[str], transcript: str) -> list[str]:
    restored: list[str] = []
    cursor = 0
    for part in parts:
        token = part.strip()
        key = [char for char in token if char.isalnum()]
        for expected in key:
            while cursor < len(transcript) and not transcript[cursor].isalnum():
                if restored and not transcript[cursor].isspace():
                    restored[-1] += transcript[cursor]
                cursor += 1
            if cursor >= len(transcript) or transcript[cursor].casefold() != expected.casefold():
                return parts
            cursor += 1
        suffix = ""
        while cursor < len(transcript) and not transcript[cursor].isalnum():
            if not transcript[cursor].isspace():
                suffix += transcript[cursor]
            cursor += 1
        restored.append(token + suffix)
    return restored


def group_time_stamps(
    items: list[object],
    transcript: str = "",
    max_chars: int = 24,
    max_seconds: float = 5.0,
    gap_seconds: float = 0.8,
) -> list[tuple[float, float, str]]:
    raw_tokens = [
        (str(item.text).strip(), float(item.start_time), float(item.end_time))
        for item in items
        if str(item.text).strip()
    ]
    if not raw_tokens:
        raise RuntimeError("Qwen3 Forced Aligner returned no timestamps")
    texts = restore_punctuation([token[0] for token in raw_tokens], transcript) if transcript else []
    tokens = [
        (texts[index] if texts else token, start, end)
        for index, (token, start, end) in enumerate(raw_tokens)
    ]

    cues: list[tuple[float, float, str]] = []
    parts: list[str] = []
    cue_start = cue_end = 0.0
    for index, (token, start, end) in enumerate(tokens):
        if end < start:
            raise RuntimeError(f"Invalid timestamp for {token!r}: {start} > {end}")
        if not parts:
            cue_start = start
        parts.append(token)
        cue_end = max(cue_end, end)
        text = join_tokens(parts)
        next_start = tokens[index + 1][1] if index + 1 < len(tokens) else None
        should_break = (
            token[-1] in SENTENCE_END
            or len(text) >= max_chars
            or cue_end - cue_start >= max_seconds
            or (next_start is not None and next_start - cue_end >= gap_seconds)
            or next_start is None
        )
        if should_break:
            start = max(cue_start, cues[-1][1] if cues else 0.0)
            end = max(start + 0.001, cue_end)
            cues.append((start, end, text))
            parts = []
            cue_end = 0.0
    return cues


def write_srt(path: Path, items: list[object], transcript: str = "") -> None:
    cues = group_time_stamps(items, transcript)
    blocks = [
        f"{index}\n{format_srt_time(start)} --> {format_srt_time(end)}\n{text}"
        for index, (start, end, text) in enumerate(cues, 1)
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe local audio or video with Qwen3-ASR.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--language", help="For example: Chinese or English")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--srt", action="store_true", help="Write timestamped SRT subtitles")
    parser.add_argument("--max-new-tokens", type=int, default=2048)
    args = parser.parse_args()

    input_path = args.input.resolve()
    if not input_path.is_file():
        raise SystemExit(f"Input file does not exist: {input_path}")
    if not MODEL_PATH.is_dir():
        raise SystemExit(f"Model directory does not exist: {MODEL_PATH}")
    if args.srt and not ALIGNER_PATH.is_dir():
        raise SystemExit(f"Forced aligner directory does not exist: {ALIGNER_PATH}")

    import torch
    from qwen_asr import Qwen3ASRModel

    if not torch.cuda.is_available():
        raise SystemExit("CUDA is required but unavailable in the Qwen3-ASR runtime")

    model_kwargs = {}
    if args.srt:
        model_kwargs = {
            "forced_aligner": str(ALIGNER_PATH),
            "forced_aligner_kwargs": {"dtype": torch.bfloat16, "device_map": "cuda:0"},
        }
    model = Qwen3ASRModel.from_pretrained(
        str(MODEL_PATH),
        dtype=torch.bfloat16,
        device_map="cuda:0",
        max_inference_batch_size=1,
        max_new_tokens=args.max_new_tokens,
        **model_kwargs,
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        audio_path = extract_audio(input_path, Path(temp_dir))
        result = model.transcribe(
            audio=str(audio_path), language=args.language, return_time_stamps=args.srt
        )[0]

    output_path = (args.output or default_output(input_path, args.srt)).resolve()
    if args.srt:
        write_srt(output_path, result.time_stamps, result.text)
    else:
        write_transcript(output_path, result.text)
    print(f"LANGUAGE {result.language}")
    print(f"OUTPUT {output_path}")
    print(result.text.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
