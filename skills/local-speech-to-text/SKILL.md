---
name: local-speech-to-text
description: >
  Transcribe local or permitted online audio and video into text or timestamped SRT subtitles with Qwen3-ASR and Qwen3 Forced Aligner on the local NVIDIA GPU, then create source-linked summary notes. Use when the user asks to read a video link, transcribe speech, extract spoken words, summarize a video, convert media to text, or create subtitles without cloud APIs.
---

# Local Speech To Text

## Cost-Aware Delegation

When subagents are available, delegate one complete online-video transcription to a subagent so the primary agent only reviews the final artifact and failures.

- Start with the lowest available subagent model tier. If the runtime cannot select a tier, use a normal subagent and state that limitation.
- Keep metadata lookup, subtitle retrieval, audio acquisition, deterministic local ASR, formatting, and link filtering in that one delegated task.
- Assign exactly one execution owner per video. Tell the delegated subagent not to re-delegate or start a second ASR process for the same media.
- Escalate only when the lower tier returns an incomplete artifact, cannot resolve conflicting metadata, or cannot repair important domain terms from evidence. Do not escalate merely because local model loading is slow.
- Keep local-file transcription on the primary agent when delegation would add more coordination than work.

Use the isolated runtime and deterministic script:

```powershell
& .agents\skills\local-speech-to-text\.venv\Scripts\python.exe `
  .agents\skills\local-speech-to-text\scripts\transcribe.py `
  "<absolute-audio-or-video-path>"
```

The command prints the transcript and, unless `--output` is passed, writes a `.txt` file under:

```text
creation\转写
```

## Online Video Reading

When the input is a video link:

1. Use `../open-video-ytdlp` to inspect metadata before downloading. Record the canonical link, title, uploader/UP, uploader profile URL, duration, and full description.
2. Create one readable per-video workspace at `creation/转写/<video-title>/`. Sanitize filename-invalid characters before creating the directory. Keep the final Markdown, downloaded audio, subtitle if present, and raw transcript together in this directory. Do not use a BV-only directory name or a separate `_codex_outputs/video-read` tree.
3. Prefer existing subtitles. If none exist, obtain only the permitted audio needed for transcription as `creation/转写/<video-title>/audio.<ext>`, then run the local command with `--output creation/转写/<video-title>/transcript.txt`.
   - For media longer than 10 minutes, pass `--max-new-tokens 8192` on the first ASR run. The default `2048` can stop mid-sentence on longer speech.
4. Do not claim to have read the video from its title or description alone. Summaries must come from subtitles or the completed transcript.
5. Extract useful links from the description. Keep official documentation, source/model repositories, workflow or model downloads, referenced tutorials/posts, and other resources needed to reproduce the video. Strip invite, referral, and tracking query parameters when the underlying page is still useful. Exclude signup-only links, generic vendor homepages, unrelated ads, social contacts, duplicates, and broken or visibly truncated URLs. Validate kept links with a lightweight request when possible. Do not guess a link's purpose when the description does not establish it.
6. Write the single final Markdown deliverable to `creation/转写/<video-title>/<video-title>.md`. On Windows, replace filename-invalid characters with readable full-width equivalents or `_` consistently in both directory and filename. Use this minimum structure:

```markdown
---
source: <canonical URL>
author: <uploader name>
author_url: <uploader profile URL>
duration: "<HH:MM:SS>"
transcribed_at: <YYYY-MM-DD>
content_type: 视频文稿
transcription: Qwen3-ASR 本地自动转写
tags:
  - <one broad topic tag>
---

# <video title>

## 重点内容
## 重要细节
## 可执行建议
## 相关资源

- [<resource name>](<URL>) — <why it is useful>

## 完整转写

<complete transcript text>
```

Match section-heading language to the spoken language; use the Chinese headings above for Chinese videos. Use one broad tag initially; use `ComfyUI` for clearly ComfyUI-focused videos. Keep the summary concise, remove promotions and repetition from the summary sections, preserve comparisons, numbers, caveats, and the speaker's final recommendation. Append the complete transcript at the end of the same file, preserving every word while adding paragraph breaks after sentence punctuation so Markdown readers display it clearly. Omit the related-resources section when no useful description links remain after filtering. If normal metadata inspection is blocked, use the platform's public metadata endpoint or the browser rather than guessing.

Pass `--language Chinese` when the language is known. Omit it for automatic detection. Pass `--output <absolute-path>` only when the user requests another destination.

For timestamped subtitles, add `--srt`:

```powershell
& .agents\skills\local-speech-to-text\.venv\Scripts\python.exe `
  .agents\skills\local-speech-to-text\scripts\transcribe.py `
  "<absolute-audio-or-video-path>" --language Chinese --srt
```

This uses the local `.agents\skills\local-speech-to-text\models\Qwen3-ForcedAligner-0.6B` model and writes an `.srt` file under the transcript output directory.

For video inputs, the script uses local FFmpeg to extract temporary 16 kHz mono WAV audio. Model weights must remain at `.agents\skills\local-speech-to-text\models\Qwen3-ASR-1.7B`.

