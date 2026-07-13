---
name: hyperframes-video
description: >
  Author, validate, preview, and render deterministic HTML video compositions
  with the locally installed HyperFrames CLI. Use when the user asks to create
  code-driven videos, animated explainers, title cards, kinetic typography,
  captioned social videos, data-driven motion graphics, or to combine local
  images, video clips, VoxCPM2 narration, subtitles, and music into MP4/WebM.
---

# HyperFrames Video

Use HyperFrames as the final composition and rendering layer. It turns HTML/CSS/media and seekable animation into MP4; it does not replace image or video generation models.

## Runtime

Always use the wrapper so HyperFrames runs with the isolated CLI, available Node/FFmpeg/Chrome runtimes, and telemetry disabled:

```powershell
powershell -ExecutionPolicy Bypass -File .agents\skills\hyperframes-video\scripts\hyperframes.ps1 <command> [arguments]
```

Common commands:

```powershell
powershell -ExecutionPolicy Bypass -File .agents\skills\hyperframes-video\scripts\hyperframes.ps1 lint <project>
powershell -ExecutionPolicy Bypass -File .agents\skills\hyperframes-video\scripts\hyperframes.ps1 check <project> --json
powershell -ExecutionPolicy Bypass -File .agents\skills\hyperframes-video\scripts\hyperframes.ps1 preview <project>
powershell -ExecutionPolicy Bypass -File .agents\skills\hyperframes-video\scripts\hyperframes.ps1 render <project> --output <absolute.mp4> --quality high --strict
```

For the local multi-Skill video pipeline, use the stable assembly and render entries instead of writing the root composition by hand:

```powershell
python scripts/assemble_video.py --manifest <project>\video-project.json
powershell -ExecutionPolicy Bypass -File scripts/render_project.ps1 -Project <project>\video
```

`assemble_video.py` copies validated scenes, narration, subtitles, segment timing, and the bundled local GSAP into one HyperFrames project. `render_project.ps1` blocks lint, runtime, and layout errors, then renders once with one worker. Subtitle contrast warnings are reported separately because HyperFrames does not account for black text stroke.

## Production Loop

1. Create each real project under `creation\视频\<project-name>\`. Keep `index.html`, local assets, renders, and verification frames together.
2. Use `local-text-to-speech` segmented synthesis for known narration text and consume its WAV/SRT/JSON directly. Use `local-speech-to-text` only for existing recordings or word-level timing. Do not invoke HyperFrames Kokoro or Whisper.
3. Build the static hero frame of every scene first, then add seekable CSS/GSAP animation. Every timed element needs a stable `id`, `data-start`, `data-duration`, and `data-track-index`; overlapping clips belong on different tracks.
4. Keep external assets local. Use ComfyUI recipes for still images and Seedance or another configured provider for generated motion clips.
5. Run `lint`, then `check`, then render. Fix errors rather than rendering around them.
6. Verify the MP4 with `ffprobe`, extract at least one representative frame, and inspect it before delivery. Confirm dimensions, duration, video/audio streams, nonblank visuals, readable text, and no overlap.

## Parallel Preparation

When the host exposes subagents, dispatch only independent preparation work:

- PPT/HTML structure and copy
- Image generation and asset placement
- Narration segmentation and VoxCPM2 synthesis

Give each subagent a separate output directory and never let two agents edit the same HTML or manifest. Keep VoxCPM2 and Qwen3 sequential on the single local GPU. The main agent owns final timing, composition assembly, render, and verification. Without subagents, run the same branches sequentially.

## Captions

Place captions on their own timed track. Default to centered white text with a thin dark stroke and shadow over a transparent background. Do not add a full-width black subtitle bar unless the user requests it or the source visuals cannot provide readable contrast.

```css
.subtitle {
  color: #fff;
  -webkit-text-stroke: 1px rgba(0,0,0,.9);
  text-shadow: 0 2px 4px rgba(0,0,0,.95), 0 0 12px rgba(0,0,0,.8);
}
```

## Render Workers

Use `--workers 1` for short static HTML/PPT/image compositions so streaming encode stays enabled. On this machine, the 30-second PPT test rendered in about 34 seconds with one worker and about 42 seconds with two. Benchmark `1` versus `auto` only for long or capture-heavy compositions; keep the faster verified setting. Multiple workers are not an automatic optimization.

Keep actual CLI execution on this Skill's wrapper so runtime discovery and telemetry settings remain consistent.

## Validation

```powershell
powershell -NoProfile -Command "& '.agents\skills\hyperframes-video\scripts\hyperframes.ps1' info"
python -m py_compile .agents\skills\hyperframes-video\scripts\assemble_video.py
```

