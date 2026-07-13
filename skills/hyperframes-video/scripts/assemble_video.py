#!/usr/bin/env python3
import argparse
import html
import json
import shutil
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE = SKILL_ROOT.parents[1]
GSAP = SKILL_ROOT / "assets" / "vendor" / "gsap.min.js"


def require_file(path: Path, label: str) -> Path:
    path = path.resolve()
    if not path.is_relative_to(WORKSPACE):
        raise ValueError(f"{label} must stay inside {WORKSPACE}: {path}")
    if not path.is_file():
        raise FileNotFoundError(f"Missing {label}: {path}")
    return path


def assemble(manifest_path: Path) -> dict:
    manifest_path = manifest_path.resolve()
    if not manifest_path.is_relative_to(WORKSPACE):
        raise ValueError(f"manifest must stay inside {WORKSPACE}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if manifest.get("schema") != "local-video-project/v1":
        raise ValueError("manifest schema must be local-video-project/v1")

    project = manifest_path.parent
    output = project / "video"
    scenes_output = output / "scenes"
    vendor_output = output / "vendor"
    output.mkdir(parents=True, exist_ok=True)
    scenes_output.mkdir(parents=True, exist_ok=True)
    vendor_output.mkdir(parents=True, exist_ok=True)

    segments_path = require_file(Path(manifest["segments"]), "segments manifest")
    segments = json.loads(segments_path.read_text(encoding="utf-8"))
    audio = require_file(Path(manifest.get("audio", segments["audio"])), "narration audio")
    srt = require_file(Path(segments["srt"]), "subtitles")
    require_file(GSAP, "local GSAP")
    total_duration = float(segments["totalDuration"])

    scenes = sorted(manifest["scenes"], key=lambda item: float(item["start"]))
    if not scenes or abs(float(scenes[0]["start"])) > 0.001:
        raise ValueError("scenes must start at 0")
    previous_end = 0.0
    scene_hosts = []
    scene_clock = []
    for index, scene in enumerate(scenes, 1):
        scene_id = str(scene.get("id", f"{index:02d}"))
        start = float(scene["start"])
        duration = float(scene["duration"])
        if start < previous_end - 0.001 or duration <= 0:
            raise ValueError(f"Invalid or overlapping scene timing: {scene_id}")
        previous_end = start + duration
        source = require_file(Path(scene["source"]), f"scene {scene_id}")
        target_dir = scenes_output / scene_id
        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.copytree(source.parent, target_dir)
        scene_hosts.append(
            f'<div id="scene-{html.escape(scene_id)}" class="scene clip" data-start="{start}" '
            f'data-duration="{duration}" data-track-index="1" data-no-timeline>'
            f'<iframe src="scenes/{html.escape(scene_id)}/index.html"></iframe></div>'
        )
        scene_clock.append({"id": f"scene-{scene_id}", "start": start, "duration": duration})

    if abs(previous_end - total_duration) > 0.05:
        raise ValueError(f"scenes end at {previous_end}, narration ends at {total_duration}")

    shutil.copy2(audio, output / "narration.wav")
    shutil.copy2(srt, output / "subtitles.srt")
    shutil.copy2(segments_path, output / "segments.json")
    shutil.copy2(GSAP, vendor_output / "gsap.min.js")

    subtitle_hosts = []
    for segment in segments["segments"]:
        subtitle_hosts.append(
            f'<div id="sub-{segment["id"]}" class="subtitle clip" data-start="{segment["start"]}" '
            f'data-duration="{segment["duration"]}" data-track-index="3"><span>'
            f'{html.escape(segment["text"])}</span></div>'
        )

    composition_id = manifest.get("id", project.name)
    width = int(manifest.get("width", 1920))
    height = int(manifest.get("height", 1080))
    fps = int(manifest.get("fps", 30))
    clock_json = json.dumps(scene_clock, ensure_ascii=False, separators=(",", ":"))
    document = f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><title>{html.escape(composition_id)}</title>
<style>@font-face{{font-family:"Microsoft YaHei";src:local("Microsoft YaHei")}}*{{box-sizing:border-box}}html,body{{margin:0;width:100%;height:100%;overflow:hidden;background:#f6f7f5}}#stage{{position:relative;width:{width}px;height:{height}px;overflow:hidden;font-family:"Microsoft YaHei",sans-serif}}.clip{{visibility:hidden}}.scene{{position:absolute;inset:0;overflow:hidden;background:#f6f7f5}}.scene iframe{{display:block;width:{width}px;height:{height}px;border:0}}.subtitle{{position:absolute;left:120px;right:120px;bottom:36px;height:116px;z-index:20;display:flex;justify-content:center;align-items:center;color:#fff;font-size:32px;font-weight:700;line-height:1.35;text-align:center;-webkit-text-stroke:3px #000;paint-order:stroke fill;pointer-events:none}}.subtitle span{{max-width:{width - 280}px}}</style>
<script src="vendor/gsap.min.js"></script></head><body>
<main id="stage" data-composition-id="{html.escape(composition_id)}" data-start="0" data-duration="{total_duration}" data-width="{width}" data-height="{height}" data-fps="{fps}">
{''.join(scene_hosts)}
<audio id="narration" src="narration.wav" data-start="0" data-duration="{total_duration}" data-track-index="2" preload="auto"></audio>
{''.join(subtitle_hosts)}
</main><script>const scenes={clock_json};const clock={{time:0}};function renderAt(time){{for(const scene of scenes){{const frame=document.getElementById(scene.id).querySelector('iframe');const render=frame?.contentWindow?.renderScene;if(typeof render==='function')render(Math.max(0,Math.min(1,(time-scene.start)/scene.duration)));}}}}window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});tl.to(clock,{{time:{total_duration},duration:{total_duration},ease:'none',onUpdate:()=>renderAt(clock.time)}});window.__timelines[{json.dumps(composition_id)}]=tl;</script></body></html>'''
    (output / "index.html").write_text(document, encoding="utf-8")
    return {"status": "assembled", "project": str(project), "videoDir": str(output), "duration": total_duration, "sceneCount": len(scenes)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(assemble(args.manifest)))


if __name__ == "__main__":
    main()
