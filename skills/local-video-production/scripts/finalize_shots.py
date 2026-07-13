#!/usr/bin/env python3
import argparse
import json
import re
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
SKILLS_ROOT = SKILL_ROOT.parent
WORKSPACE = SKILLS_ROOT.parent.parent if SKILLS_ROOT.parent.name == ".agents" else SKILLS_ROOT.parent
FINALIZER = SKILL_ROOT / "scripts" / "finalize_project.ps1"
SHOT_NAME = re.compile(r"^(\d+)-分镜$")
SRT_TIME = re.compile(
    r"^(\d{2}):(\d{2}):(\d{2})[,.](\d{3})\s+-->\s+"
    r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})$"
)
MD_SUBTITLE = re.compile(r"^-\s+`(.+?)`\s+(.+)$")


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


def srt_seconds(groups: tuple[str, ...]) -> float:
    hours, minutes, seconds, milliseconds = map(int, groups)
    return hours * 3600 + minutes * 60 + seconds + milliseconds / 1000


def parse_markdown_subtitles(path: Path) -> list[tuple[float, float, str]]:
    cues = []
    for raw_line in markdown_section(path, "字幕").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        item = MD_SUBTITLE.match(line)
        timing = SRT_TIME.match(item.group(1)) if item else None
        if not item or not timing:
            raise ValueError(f"Untimed subtitle in {path}; run project TTS preparation first")
        start = srt_seconds(timing.groups()[:4])
        end = srt_seconds(timing.groups()[4:])
        text = item.group(2).strip()
        if end <= start or not text:
            raise ValueError(f"Invalid subtitle cue in {path}")
        cues.append((start, end, text))
    if not cues:
        raise ValueError(f"No subtitles found in {path}")
    return cues


def srt_timestamp(seconds: float) -> str:
    milliseconds = round(seconds * 1000)
    hours, milliseconds = divmod(milliseconds, 3_600_000)
    minutes, milliseconds = divmod(milliseconds, 60_000)
    whole_seconds, milliseconds = divmod(milliseconds, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{milliseconds:03d}"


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


def build_work_project(project: Path, work: Path) -> dict:
    master = project / "00-文案与制作.md"
    if not master.is_file():
        raise FileNotFoundError(f"Missing master document: {master}")
    shots = discover_shots(project)
    shot_narration = []
    shot_subtitles = {}
    for _, shot in shots:
        for name in ("分镜.md", "旁白.wav", "画面.html"):
            if not (shot / name).is_file():
                raise FileNotFoundError(f"Missing {name}: {shot}")
        shot_narration.append(markdown_section(shot / "分镜.md", "旁白"))
        shot_subtitles[shot] = parse_markdown_subtitles(shot / "分镜.md")

    master_narration = markdown_section(master, "当前成片旁白")
    normalize = lambda value: re.sub(r"\s+", "", value)
    if normalize(master_narration) != normalize("".join(shot_narration)):
        raise ValueError("Shot narration does not match the master document")

    work.mkdir(parents=True, exist_ok=True)
    scenes_root = work / "scenes"
    scenes_root.mkdir()
    audio_path = work / "narration.wav"
    subtitle_path = work / "subtitles.srt"
    segments_path = work / "segments.json"
    manifest_path = work / "video-project.json"

    params = None
    position_frames = 0
    scenes = []
    segments = []
    with wave.open(str(audio_path), "wb") as destination:
        for number, shot in shots:
            with wave.open(str(shot / "旁白.wav"), "rb") as source:
                current = source.getparams()
                signature = (current.nchannels, current.sampwidth, current.framerate, current.comptype)
                if params is None:
                    params = current
                    destination.setparams(current)
                elif signature != (params.nchannels, params.sampwidth, params.framerate, params.comptype):
                    raise ValueError(f"Incompatible WAV format: {shot / '旁白.wav'}")
                start = position_frames / current.framerate
                frames = source.readframes(current.nframes)
                destination.writeframes(frames)
                position_frames += current.nframes
                duration = current.nframes / current.framerate

            scene_dir = scenes_root / f"{number:02d}"
            scene_dir.mkdir()
            shutil.copy2(shot / "画面.html", scene_dir / "index.html")
            for resource in shot.iterdir():
                if resource.name in {"分镜.md", "旁白.wav", "字幕.srt", "画面.html"}:
                    continue
                target = scene_dir / resource.name
                shutil.copytree(resource, target) if resource.is_dir() else shutil.copy2(resource, target)

            for local_start, local_end, text in shot_subtitles[shot]:
                if local_end > duration + 0.05:
                    raise ValueError(f"Subtitle exceeds audio duration: {shot / '分镜.md'}")
                segments.append(
                    {
                        "id": len(segments) + 1,
                        "text": text,
                        "start": round(start + local_start, 6),
                        "end": round(start + local_end, 6),
                        "duration": round(local_end - local_start, 6),
                    }
                )
            scenes.append(
                {
                    "id": f"{number:02d}",
                    "start": round(start, 6),
                    "duration": round(duration, 6),
                    "source": str((scene_dir / "index.html").resolve()),
                }
            )

    if params is None:
        raise ValueError("No shot audio found")
    total_duration = position_frames / params.framerate
    subtitle_blocks = [
        f"{item['id']}\n{srt_timestamp(item['start'])} --> {srt_timestamp(item['end'])}\n{item['text']}"
        for item in segments
    ]
    subtitle_path.write_text("\n\n".join(subtitle_blocks) + "\n", encoding="utf-8")
    segments_path.write_text(
        json.dumps(
            {
                "schema": "segmented-tts/v1",
                "audio": str(audio_path.resolve()),
                "srt": str(subtitle_path.resolve()),
                "sampleRate": params.framerate,
                "gapMs": 0,
                "totalDuration": round(total_duration, 6),
                "segments": segments,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    manifest_path.write_text(
        json.dumps(
            {
                "schema": "local-video-project/v1",
                "id": "main",
                "width": 1920,
                "height": 1080,
                "fps": 30,
                "audio": str(audio_path.resolve()),
                "segments": str(segments_path.resolve()),
                "scenes": scenes,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return {"manifest": manifest_path, "duration": round(total_duration, 6), "shots": len(shots)}


def self_test() -> None:
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp) / "中文项目"
        project.mkdir()
        (project / "00-文案与制作.md").write_text(
            "# Test\n\n## 当前成片旁白\n\n第一句。第二句。\n", encoding="utf-8"
        )
        for number, text, frames in ((1, "第一句。", 800), (2, "第二句。", 1600)):
            shot = project / f"{number:02d}-分镜"
            shot.mkdir()
            (shot / "分镜.md").write_text(
                f"# 分镜 {number:02d}\n\n## 旁白\n\n{text}\n\n"
                f"## 字幕\n\n- `00:00:00,000 --> {srt_timestamp(frames / 8000)}` {text}\n\n"
                f"## 画面\n\n测试\n\n## 图片需求\n\n- 无\n",
                encoding="utf-8",
            )
            with wave.open(str(shot / "旁白.wav"), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(8000)
                wav.writeframes(b"\0" * frames * 2)
            (shot / "画面.html").write_text(
                "<!doctype html><script>window.renderScene=()=>{};</script>", encoding="utf-8"
            )
        result = build_work_project(project, Path(temp) / "work")
        manifest = json.loads(result["manifest"].read_text(encoding="utf-8"))
        assert result == {"manifest": Path(temp) / "work" / "video-project.json", "duration": 0.3, "shots": 2}
        assert manifest["scenes"][1]["start"] == 0.1
        assert manifest["id"] == "main"
        assert "00:00:00,100 --> 00:00:00,300" in (
            Path(temp) / "work" / "subtitles.srt"
        ).read_text(encoding="utf-8")
    print("shot finalizer self-test passed")


def main() -> None:
    parser = argparse.ArgumentParser(description="Render numbered shot folders using measured WAV durations.")
    parser.add_argument("--project", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return
    if not args.project:
        parser.error("--project is required")
    project = args.project.resolve()
    if not project.is_dir() or not project.is_relative_to(WORKSPACE):
        parser.error(f"project must be a directory inside {WORKSPACE}")

    with tempfile.TemporaryDirectory(prefix=".render-", dir=project) as temporary:
        work = Path(temporary)
        prepared = build_work_project(project, work)
        command = [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(FINALIZER),
            "-Manifest",
            str(prepared["manifest"]),
        ]
        result = subprocess.run(command, capture_output=True, check=False)
        if result.returncode:
            message = (result.stderr or result.stdout).decode(errors="replace").strip()
            raise RuntimeError(f"Final render failed: {message}")
        rendered = work / "video" / "renders" / "final.mp4"
        if not rendered.is_file():
            raise FileNotFoundError(f"Renderer produced no final video: {rendered}")
        output_dir = project / "99-最终合成"
        output_dir.mkdir(exist_ok=True)
        output = output_dir / "最终视频.mp4"
        pending = output.with_suffix(".tmp.mp4")
        shutil.copy2(rendered, pending)
        pending.replace(output)
        print(
            json.dumps(
                {
                    "status": "passed",
                    "video": str(output.resolve()),
                    "duration": prepared["duration"],
                    "shots": prepared["shots"],
                }
            )
        )


if __name__ == "__main__":
    main()
