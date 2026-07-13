---
name: local-video-production
description: Orchestrate complete local animated HTML video production by coordinating local TTS, shot-specific assets and HTML, HyperFrames rendering, and FFmpeg verification. Use when a confirmed script must become a locally rendered narrated video.
---

# Local Video Production

This Skill is the main scheduler. It delegates model and rendering work to owning Skills and keeps the video project readable by organizing every durable artifact around its shot.

## Agent routing contract

The main Agent owns the master document, shot contracts, dispatch, final timeline, and final MP4. Delegate only work with a clear specialist owner:

| Stage | Agent | Skill | Model | Write scope |
| --- | --- | --- | --- | --- |
| Planning and scheduling | current main Agent | `local-video-production` | current session model | master MD, shot MD files, dispatch, and final delivery |
| HTML scene production | `open-video-web-stage-agent` | `open-video-web-stage` | `gpt-5.6-terra`, `high` reasoning | only its assigned `NN-分镜/画面.html` |
| Required image production | `gpt-image-2-agent` | `gpt-image-2` | explicit provider/model selected for the project | only image files inside its assigned shot directory |
| Narration production | no LLM subagent | `local-text-to-speech` | deterministic local VoxCPM2 script | each shot's `旁白.wav` and timed subtitle bullets in `分镜.md` |
| Timeline, render, and QA | no LLM subagent | `local-video-production`, `hyperframes-video`, `open-video-ffmpeg` | deterministic local scripts | temporary assembly data and `99-最终合成/最终视频.mp4` |

Every HTML worker spawn must explicitly pass all three values below:

```yaml
agent_type: open-video-web-stage-agent
model: gpt-5.6-terra
reasoning_effort: high
```

The specialist Agent configuration selects its Skill but does not pin its model. Never omit the model override, never use `default` or a generic worker for HTML scenes, and never allow the worker to inherit the global model. Do not have the main Agent handwrite scene HTML while the specialist Agent is available.

Dispatch at most `min(remaining shots, available host concurrency, 6)` HTML workers at a time. Refill a slot as soon as its worker finishes. TTS remains one main-Agent script invocation because the GPU model must load only once. Final assembly and routine QA also remain deterministic main-Agent script calls; use `open-video-ffmpeg-agent` only to diagnose a media failure that the normal verifier cannot explain.

## Project contract

Create one root at `creation\视频\<video-name>\`:

```text
<project>/
├─ 00-文案与制作.md
├─ 01-分镜/
│  ├─ 分镜.md
│  ├─ 旁白.wav
│  ├─ 画面.html
│  └─ <actual image files, only when required>
├─ 02-分镜/
│  └─ ...
└─ 99-最终合成/
   └─ 最终视频.mp4
```

Do not retain project JSON, runtime dependency copies, sentence-level audio, render logs, or QA files after a successful final render. Models, runtimes, fixed voice profiles, and voice-selection samples remain in their owning Skills.

## 1. Confirm the master document

The main Agent writes `00-文案与制作.md` with the exact final narration, initial shot division, global visual system, motion rules, subtitle treatment, and production method. Present it once and wait for explicit user confirmation.

After confirmation, the master narration is frozen. Concatenating every shot's `## 旁白` section in numeric order must reproduce it exactly. A narration change invalidates all shot audio, subtitle timing, and the final video.

## 2. Create shot contracts

Create one numbered directory per confirmed shot. Every `分镜.md` uses exactly these headings:

```markdown
# 分镜 01

## 旁白

Exact contiguous excerpt from the master narration.

## 字幕

- Leave empty to reuse narration automatically, or add one custom display cue per narration sentence.

## 画面

Shot-specific composition and motion requirements. The master document remains the visual authority.

## 图片需求

- 无
```

Keep subtitle text beside the narration in this Markdown file. When the section is empty, code copies the narration sentences automatically; otherwise it uses the untimed bullets supplied there. The TTS script replaces the section with exact local-time bullets such as ``- `00:00:00,000 --> 00:00:02,340` 字幕文本。`` Do not create a per-shot SRT or estimate duration manually. Fixed filenames are the contract, so no persistent JSON manifest is needed.

## 3. Run the parallel production stage

Run the TTS `--doctor` entry before dispatch. Do not start either branch until it reports `ready: true`; at least `8192 MiB` free VRAM is required. When the already-authorized local ComfyUI process on port 8188 is the blocker, stop that process and never restore it automatically after production.

After the master document and shot Markdown files are confirmed, start these two branches together:

- **Audio branch:** run the project TTS command once. VoxCPM2 loads once, uses the fixed reference voice for every sentence, writes each `旁白.wav`, measures generated sentence WAVs, and writes exact local subtitle times back into each `分镜.md`.
- **Visual branch:** generate each shot's requested images and `画面.html`. Independent shots may use parallel workers. A shot that needs an image waits only for its own image.

Run the audio branch with:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe `
  .agents\skills\local-text-to-speech\scripts\synthesize_segments.py `
  --project "<absolute-project-directory>" `
  --gap-ms 200
```

For each visual worker, provide only `00-文案与制作.md`, its own `分镜.md`, and its own directory. The HTML must implement deterministic `window.renderScene(progress)` motion using relative `0..1` progress and must not hardcode seconds. It owns only composition and within-shot motion; the final code owns actual duration, cumulative starts, subtitles, and cross-shot timing.

Validate each HTML file through `open-video-web-stage`. Stop on an invalid shot and fix the owning workflow rather than rewriting confirmed narration or changing audio speed.

## 4. Build the unified timeline and verify

Run the single deterministic entry:

```powershell
& .agents\skills\local-text-to-speech\.venv\Scripts\python.exe `
  .agents\skills\local-video-production\scripts\finalize_shots.py `
  --project "<absolute-project-directory>"
```

The script must:

1. scan `NN-分镜` directories in numeric order;
2. require each MD, WAV, and HTML file;
3. read each WAV duration from its frame count;
4. read timed subtitle bullets from each MD, offset them cumulatively, and create one temporary SRT;
5. render each HTML for exactly its WAV duration;
6. run FFmpeg stream, full-decode, and verification-frame checks;
7. write only `<project>/99-最终合成/最终视频.mp4` and remove temporary assembly files.

The generated HyperFrames composition always uses the ASCII internal ID `main`; never derive a runtime ID from a Chinese or user-facing project name. A failed HyperFrames check must return the first concrete error code and message, not only aggregate counts.

Do not hand-split audio, calculate timestamps, write SRT, build manifests, concatenate WAVs, or offset shots. Those are deterministic script responsibilities.

Return and display that MP4 with its absolute path. The requested video is incomplete until this file passes verification.

## Failure rule

Never estimate timing, synthesize silence, change playback speed, substitute another voice, or keep a knowingly temporary result. Report insufficient VRAM, missing shot files, untimed MD subtitles, narration drift, invalid HTML, render failure, or failed media verification as the owning-stage error.

