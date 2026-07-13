#!/usr/bin/env python3
import argparse
import json
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


WORKSPACE = Path(__file__).resolve().parents[3]
SKILL_ROOT = Path(__file__).resolve().parent.parent
PYTHON = SKILL_ROOT / ".venv" / "Scripts" / "python.exe"
MODEL = SKILL_ROOT / "models" / "VoxCPM2"
DEFAULT_REFERENCE = SKILL_ROOT / "assets" / "voices" / "default" / "reference.wav"
MIN_FREE_VRAM_MIB = 8192
SHOT_NAME = re.compile(r"^(\d+)-分镜$")
TIMED_SUBTITLE = re.compile(
    r"^-\s+(?:`\d{2}:\d{2}:\d{2}[,.]\d{3}\s+-->\s+"
    r"\d{2}:\d{2}:\d{2}[,.]\d{3}`\s+)?(.+)$"
)


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"[ \t]+", " ", text.strip())
    return [part.strip() for part in re.findall(r"[^。！？!?；;\n]+[。！？!?；;]?", text) if part.strip()]


def markdown_section(path: Path, heading: str) -> str:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    marker = f"## {heading}"
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == marker) + 1
    except StopIteration as error:
        raise ValueError(f"{path} is missing {marker}") from error
    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start:end]).strip()


def replace_markdown_section(path: Path, heading: str, body: str) -> None:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    marker = f"## {heading}"
    try:
        start = next(index for index, line in enumerate(lines) if line.strip() == marker) + 1
    except StopIteration as error:
        raise ValueError(f"{path} is missing {marker}") from error
    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    updated = lines[:start] + ["", *body.splitlines(), ""] + lines[end:]
    path.write_text("\n".join(updated).rstrip() + "\n", encoding="utf-8")


def discover_shots(project: Path) -> list[tuple[int, Path]]:
    shots = []
    for path in project.iterdir():
        match = SHOT_NAME.match(path.name) if path.is_dir() else None
        if match:
            shots.append((int(match.group(1)), path))
    shots.sort(key=lambda item: item[0])
    if not shots or [number for number, _ in shots] != list(range(1, len(shots) + 1)):
        raise ValueError("Shot directories must be continuous from 01-分镜")
    return shots


def read_shot_specs(project: Path) -> list[dict]:
    specs = []
    for number, shot in discover_shots(project):
        document = shot / "分镜.md"
        narration = split_sentences(markdown_section(document, "旁白"))
        subtitle_section = markdown_section(document, "字幕")
        subtitles = list(narration)
        if subtitle_section:
            subtitles = []
            for raw_line in subtitle_section.splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                match = TIMED_SUBTITLE.match(line)
                subtitles.extend(split_sentences(match.group(1) if match else line))
        if not narration or len(narration) != len(subtitles):
            raise ValueError(
                f"{document} must contain one subtitle cue for each narration sentence "
                f"({len(narration)} narration, {len(subtitles)} subtitles)"
            )
        specs.append(
            {
                "number": number,
                "path": shot,
                "document": document,
                "narration": narration,
                "subtitles": subtitles,
            }
        )
    return specs


def srt_time(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    secs, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def parse_free_vram(gpu: str | None) -> int | None:
    match = re.search(r"(\d+)\s*MiB\s*$", gpu.splitlines()[0]) if gpu else None
    return int(match.group(1)) if match else None


def has_required_vram(free_vram: int | None) -> bool:
    return free_vram is not None and free_vram >= MIN_FREE_VRAM_MIB


def gpu_status() -> tuple[str | None, int | None]:
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return None, None
    result = subprocess.run(
        [nvidia_smi, "--query-gpu=name,memory.total,memory.used,memory.free", "--format=csv,noheader"],
        capture_output=True,
        text=True,
        check=False,
    )
    gpu = result.stdout.strip() or None
    return gpu, parse_free_vram(gpu)


def assemble(
    wavs: list[Path], texts: list[str], output: Path, gap_ms: int, write_sidecars: bool = True
) -> dict:
    if len(wavs) != len(texts):
        raise RuntimeError(f"Expected {len(texts)} WAV files, found {len(wavs)}")

    output.parent.mkdir(parents=True, exist_ok=True)
    segments = []
    position_frames = 0
    params = None

    with wave.open(str(output), "wb") as destination:
        for index, (wav_path, text) in enumerate(zip(wavs, texts), 1):
            with wave.open(str(wav_path), "rb") as source:
                current = source.getparams()
                signature = (current.nchannels, current.sampwidth, current.framerate, current.comptype)
                if params is None:
                    params = current
                    destination.setparams(current)
                elif signature != (params.nchannels, params.sampwidth, params.framerate, params.comptype):
                    raise RuntimeError(f"Incompatible WAV format: {wav_path}")

                frames = source.readframes(current.nframes)
                start = position_frames / current.framerate
                destination.writeframes(frames)
                position_frames += current.nframes
                end = position_frames / current.framerate
                segments.append(
                    {
                        "id": index,
                        "text": text,
                        "audio": str(wav_path.resolve()),
                        "start": round(start, 6),
                        "end": round(end, 6),
                        "duration": round(end - start, 6),
                    }
                )

                if index < len(wavs) and gap_ms:
                    gap_frames = round(current.framerate * gap_ms / 1000)
                    destination.writeframes(b"\0" * gap_frames * current.nchannels * current.sampwidth)
                    position_frames += gap_frames

    if params is None:
        raise RuntimeError("No WAV files to assemble")

    total_duration = position_frames / params.framerate
    manifest = {
        "schema": "segmented-tts/v1",
        "audio": str(output.resolve()),
        "sampleRate": params.framerate,
        "gapMs": gap_ms,
        "totalDuration": round(total_duration, 6),
        "segments": segments,
    }
    if write_sidecars:
        srt_path = output.with_suffix(".srt")
        srt_blocks = [
            f"{segment['id']}\n{srt_time(segment['start'])} --> {srt_time(segment['end'])}\n{segment['text']}"
            for segment in segments
        ]
        srt_path.write_text("\n\n".join(srt_blocks) + "\n", encoding="utf-8")
        manifest["srt"] = str(srt_path.resolve())
        manifest_path = output.with_suffix(".segments.json")
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return manifest


def synthesize_batch(
    sentences: list[str],
    segment_dir: Path,
    control: str,
    reference_audio: Path | None,
    device: str,
) -> list[Path]:
    segment_dir.mkdir(parents=True, exist_ok=True)
    for stale in segment_dir.glob("output_*.wav"):
        stale.unlink()
    input_path = segment_dir / "sentences.txt"
    input_path.write_text("\n".join(sentences) + "\n", encoding="utf-8")
    command = [
        str(PYTHON),
        "-m",
        "voxcpm.cli",
        "batch",
        "--input",
        str(input_path),
        "--output-dir",
        str(segment_dir),
        "--control",
        control,
        "--model-path",
        str(MODEL),
        "--device",
        device,
        "--local-files-only",
        "--no-denoiser",
        "--no-optimize",
    ]
    if reference_audio:
        command.extend(["--reference-audio", str(reference_audio.resolve())])
    subprocess.run(command, check=True)
    wavs = sorted(segment_dir.glob("output_*.wav"))
    if len(wavs) != len(sentences):
        raise RuntimeError(f"Expected {len(sentences)} generated WAV files, found {len(wavs)}")
    return wavs


def assemble_project(specs: list[dict], wavs: list[Path], gap_ms: int) -> dict:
    expected = sum(len(spec["narration"]) for spec in specs)
    if len(wavs) != expected:
        raise RuntimeError(f"Expected {expected} generated WAV files, found {len(wavs)}")
    cursor = 0
    prepared = []
    try:
        for spec in specs:
            count = len(spec["narration"])
            pending = spec["path"] / ".旁白.pending.wav"
            manifest = assemble(
                wavs[cursor : cursor + count],
                spec["subtitles"],
                pending,
                gap_ms,
                write_sidecars=False,
            )
            cursor += count
            prepared.append((spec, pending, manifest))

        results = []
        for spec, pending, manifest in prepared:
            pending.replace(spec["path"] / "旁白.wav")
            subtitle_body = "\n".join(
                f"- `{srt_time(item['start'])} --> {srt_time(item['end'])}` {item['text']}"
                for item in manifest["segments"]
            )
            replace_markdown_section(spec["document"], "字幕", subtitle_body)
            results.append(
                {
                    "shot": spec["number"],
                    "duration": manifest["totalDuration"],
                    "cues": len(manifest["segments"]),
                }
            )
    finally:
        for _, pending, _ in prepared:
            pending.unlink(missing_ok=True)
    return {"status": "passed", "shots": results}


def self_test() -> None:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        wavs = []
        for index, frames in enumerate((800, 1600), 1):
            path = root / f"output_{index:03d}.wav"
            with wave.open(str(path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\0" * frames * 2)
            wavs.append(path)
        manifest = assemble(wavs, ["第一句。", "第二句。"], root / "final.wav", 200)
        assert manifest["segments"][0]["start"] == 0
        assert manifest["segments"][1]["start"] == 0.3
        assert manifest["totalDuration"] == 0.5
        assert (root / "final.srt").exists()
        assert (root / "final.segments.json").exists()
        project = root / "project"
        project.mkdir()
        for number, narration in ((1, "第一句。"), (2, "第二句。")):
            shot = project / f"{number:02d}-分镜"
            shot.mkdir()
            (shot / "分镜.md").write_text(
                f"# 分镜 {number:02d}\n\n## 旁白\n\n{narration}\n\n"
                f"## 字幕\n\n{'- ' + narration if number == 1 else ''}\n\n## 画面\n\n测试\n",
                encoding="utf-8",
            )
        project_result = assemble_project(read_shot_specs(project), wavs, 200)
        assert project_result["shots"][1]["duration"] == 0.2
        assert not (project / "01-分镜" / "字幕.srt").exists()
        assert "`00:00:00,000 --> 00:00:00,100`" in (
            project / "01-分镜" / "分镜.md"
        ).read_text(encoding="utf-8")
        assert parse_free_vram("GPU, 16384 MiB, 9 MiB, 16165 MiB") == 16165
        assert has_required_vram(8192)
        assert not has_required_vram(5164)
    print("segmented TTS self-test passed")


def doctor() -> None:
    gpu, free_vram = gpu_status()
    checks = {
        "voxcpm": PYTHON.is_file(),
        "model": MODEL.is_dir(),
        "referenceAudio": DEFAULT_REFERENCE.is_file(),
        "gpu": gpu,
        "freeVramMiB": free_vram,
        "minimumFreeVramMiB": MIN_FREE_VRAM_MIB,
    }
    checks["ready"] = (
        checks["voxcpm"]
        and checks["model"]
        and checks["referenceAudio"]
        and has_required_vram(free_vram)
    )
    print(json.dumps(checks, ensure_ascii=False, indent=2))
    if not checks["ready"]:
        raise SystemExit(1)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sentence-level VoxCPM2 narration.")
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--text")
    source.add_argument("--text-file", type=Path)
    source.add_argument("--project", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--control", default="自然、清晰、沉稳的中文解说，语速适中，句间停顿明确")
    parser.add_argument("--gap-ms", type=int, default=200)
    parser.add_argument("--reference-audio", type=Path, default=DEFAULT_REFERENCE)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    args = parser.parse_args()

    if args.doctor:
        doctor()
        return
    if args.self_test:
        self_test()
        return
    if args.gap_ms < 0:
        parser.error("--gap-ms must be non-negative")
    if args.reference_audio and not args.reference_audio.is_file():
        parser.error(f"reference audio does not exist: {args.reference_audio}")
    if not PYTHON.is_file() or not MODEL.is_dir():
        parser.error("VoxCPM2 runtime or model is missing; run --doctor")
    if args.device.startswith("cuda"):
        _, free_vram = gpu_status()
        if not has_required_vram(free_vram):
            parser.error(
                f"VoxCPM2 requires at least {MIN_FREE_VRAM_MIB} MiB free VRAM; "
                f"found {free_vram if free_vram is not None else 'unknown'}. "
                "Stop ComfyUI or other GPU workloads, then rerun --doctor."
            )

    if args.project:
        if args.output:
            parser.error("--output cannot be combined with --project")
        project = args.project.resolve()
        if not project.is_dir() or not project.is_relative_to(WORKSPACE):
            parser.error(f"project must be a directory inside {WORKSPACE}")
        specs = read_shot_specs(project)
        sentences = [sentence for spec in specs for sentence in spec["narration"]]
        with tempfile.TemporaryDirectory(prefix=".tts-", dir=project) as temporary:
            wavs = synthesize_batch(
                sentences,
                Path(temporary) / "segments",
                args.control,
                args.reference_audio,
                args.device,
            )
            print(json.dumps(assemble_project(specs, wavs, args.gap_ms), ensure_ascii=False, indent=2))
        return

    if not args.output or (args.text is None and args.text_file is None):
        parser.error("--output and one of --text/--text-file are required")
    if args.output.suffix.lower() != ".wav":
        parser.error("--output must use the .wav extension")
    text = args.text if args.text is not None else args.text_file.read_text(encoding="utf-8")
    sentences = split_sentences(text)
    if not sentences:
        parser.error("input contains no sentences")

    output = args.output.resolve()
    if not output.is_relative_to(WORKSPACE):
        parser.error(f"output must stay inside {WORKSPACE}")
    segment_dir = output.parent / f"{output.stem}_segments"
    wavs = synthesize_batch(sentences, segment_dir, args.control, args.reference_audio, args.device)
    manifest = assemble(wavs, sentences, output, args.gap_ms)
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
