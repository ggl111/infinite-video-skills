---
name: open-video-ffmpeg
description: Use FFmpeg and ffprobe for local video processing in E:\infinite. Trigger when Codex needs to inspect video/audio metadata, verify MP4 outputs, concatenate rendered frames, mux narration audio with silent video, transcode formats, extract thumbnails, or debug ffmpeg command lines for project videos under creation/创作.
---

# Open Video FFmpeg

Use this Skill for deterministic local video processing with `ffmpeg` and `ffprobe`.

## Local Tools

- `ffmpeg`: `.agents\skills\open-video-ffmpeg\runtime\bin\ffmpeg.exe`
- `ffprobe`: `.agents\skills\open-video-ffmpeg\runtime\bin\ffprobe.exe`

## Workflow

1. For inspection, run this Skill's `scripts/probe-video.ps1`.
2. For final acceptance, run `scripts/verify-video.ps1`; it requires video and audio streams, performs a full decode, extracts a representative frame, and writes `verification.json`.
3. For frame-sequence assembly, use the project renderer first if it exists (`render_video.py`), otherwise use `ffmpeg` concat/image-sequence recipes in `references/recipes.md`.
4. For voiced output, keep silent preview and voiced MP4 separate. Do not overwrite silent previews unless the user asks.
5. Verify every final MP4 with `ffprobe`: width, height, frame rate, duration, and audio streams.

## Commands

```powershell
powershell -ExecutionPolicy Bypass -File .codex\skills\open-video-ffmpeg\scripts\probe-video.ps1 -Path "creation\创作\<项目名>\视频\<视频工程名>\output\final.mp4"
powershell -ExecutionPolicy Bypass -File .codex\skills\open-video-ffmpeg\scripts\verify-video.ps1 -Path "<absolute-final.mp4>"
```

Read `references/recipes.md` for common command patterns.

