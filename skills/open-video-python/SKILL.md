---
name: open-video-python
description: Use Python-based open-source video libraries for local frame generation, image compositing, media analysis, contact sheets, and project-specific render scripts. Trigger when working with render_video.py, Pillow, moviepy, OpenCV/cv2, numpy, imageio, or scripted video frames under creation/创作.
---

# Open Video Python

Use this Skill for Python video code and local render scripts.

## Available Python Stack

- Python: resolve from `PATH` with `Get-Command python`
- Available libraries in this environment: `PIL`, `moviepy`, `cv2`, `numpy`, `imageio`
- Not currently detected: `matplotlib`

## Workflow

1. Run this Skill's `scripts/check-libs.ps1` before relying on optional Python libraries.
2. Prefer project-local `render_video.py` when a video project already has one.
3. Put generated frames in `frames/`, logs in `logs/`, and playable outputs in `output/`.
4. Use this Skill's `scripts/make-contact-sheet.py` when you need a quick visual overview of generated frames.
5. Use `open-video-ffmpeg` after rendering frames to verify or mux the final MP4.

## Existing Render Scripts

See `references/render-scripts.md` for current project renderers and outputs.

