---
name: open-video-web-stage
description: Use open web tooling for browser-rendered video stages. Trigger when Codex needs to build or manage HTML/CSS/JavaScript/React/Vite 16:9 video scenes, inspect local web stages, organize presentation folders, or bridge web-video-presentation / web-design-engineer outputs into the local video pipeline.
---

# Open Video Web Stage

Use this Skill for browser-rendered video scenes and web-stage production.

## Local Tools

- Node: resolve from `PATH` with `Get-Command node`
- npm: resolve from `PATH` with `Get-Command npm`

## Related Skills

- `hyperframes`: official visual styles, composition rules, captions, transitions, and motion patterns.
- `gsap`: official deterministic animation patterns.
- `hyperframes-registry`: optional reusable blocks selected before scene dispatch.
- `web-video-presentation`: article/script to interactive 16:9 web video.
- `web-design-engineer`: custom HTML/CSS/React visual stage.
- `browser:control-in-app-browser`: open local stages, inspect, screenshot, and verify layout.

## Workflow

1. Read the project `design.md` selected by the main Agent. It is the only visual authority; do not load the full upstream HyperFrames, GSAP, or Registry libraries inside a scene task.
2. For a product promo or explanatory statement scene, copy `assets/scene-template.html`. It is the accepted Editorial Signal visual template: large asymmetric typography, a restricted functional palette, and frame-driven motion. Edit only its `SCENE` object on the first pass; do not rewrite its CSS, layout, or animation system.
3. Keep all visible content inside `#scene-content`; its fixed bottom inset reserves the subtitle band.
4. Adapt the selected official pattern to deterministic `window.renderScene(progress)` without timers, clicks, or autonomous playback.
5. Run `scripts/validate-scenes.mjs` on every scene before handing it to the orchestration Skill.
6. Hand validated scenes to `hyperframes-video` for assembly and rendering.

Before expanding this visual system to a batch, render one representative scene near `progress=0.65` and get user acceptance. Reuse the accepted palette, typography, spacing, and motion grammar across later scenes; vary composition only when the scene's editorial job requires it.

```powershell
node scripts/validate-scenes.mjs <scene-01.html> <scene-02.html>
```

Run this Skill's `scripts/list-stage-files.ps1` to inventory current HTML and presentation files.

