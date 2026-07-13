# Python Render Scripts

## Current Project Renderers

| Project | Renderer |
| --- | --- |
| 当前项目功能介绍 | `creation/创作/我们为什么做无限画布/视频/当前项目功能介绍/render_video.py` |
| Anthropic sample | `creation/创作/anthropic-mythos-fable-short/视频/render_video.py` |

## Current Outputs

| Project | Output |
| --- | --- |
| 当前项目功能介绍 | `creation/创作/我们为什么做无限画布/视频/当前项目功能介绍/output/current-project-intro-silent.mp4` |
| Anthropic sample | `creation/创作/anthropic-mythos-fable-short/视频/output/anthropic-mythos-fable-with-minimax.mp4` |

## Library Roles

- `PIL`: draw text, UI mockups, still frames, contact sheets.
- `moviepy`: programmatic clips and basic editing.
- `cv2`: frame analysis, resize/crop, computer-vision checks.
- `numpy`: pixel arrays and numeric transforms.
- `imageio`: image/video reading and writing helpers.

## Rules

- Keep project-specific renderers inside the video project folder.
- Make renderers resolve paths from `Path(__file__).resolve().parent`.
- If a renderer needs the workspace root, locate `.infinite` by walking parents instead of hard-coding parent depth.
- Regenerate `output/concat.txt` after moving a video project.
