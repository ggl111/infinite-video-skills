---
name: open-video-ytdlp
description: Use yt-dlp for permitted online media sources. Trigger when Codex needs to inspect metadata for a URL, download user-authorized reference video/audio, extract thumbnails/subtitles where allowed, or collect public source material for a local video project under creation/创作.
---

# Open Video yt-dlp

Use this Skill for URL-based media metadata and permitted downloads.

## Local Tool

- `yt-dlp`: resolve from `PATH` with `Get-Command yt-dlp`

## Safety

- Only download media when the user has provided the URL and the intended use is allowed.
- Prefer metadata inspection before download.
- Put downloaded project-specific material under `creation/创作/<项目名>/图文/资料/` or `creation/创作/<项目名>/视频/<视频工程名>/assets/source/`.
- Network access may require approval in this environment.

## Commands

```powershell
powershell -ExecutionPolicy Bypass -File .codex\skills\open-video-ytdlp\scripts\check-ytdlp.ps1
powershell -ExecutionPolicy Bypass -File .codex\skills\open-video-ytdlp\scripts\inspect-url.ps1 -Url "https://example.com/video"
```

Read `references/usage.md` for output layout and download policy.

