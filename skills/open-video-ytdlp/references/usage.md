# yt-dlp Usage

## Metadata First

Inspect metadata before downloading:

```powershell
yt-dlp --dump-json --no-download <url>
```

## Download Layout

Use these target areas:

- Source/reference material: `creation/创作/<项目名>/图文/资料/`
- Video-project material: `creation/创作/<项目名>/视频/<视频工程名>/assets/source/`

## Download Template

```powershell
yt-dlp -o "<target>\%(title).120s [%(id)s].%(ext)s" <url>
```

## Constraints

- Do not download copyrighted or restricted media unless the user has provided a permitted use.
- Do not store credentials or cookies in project folders.
- Network operations may need explicit approval.
