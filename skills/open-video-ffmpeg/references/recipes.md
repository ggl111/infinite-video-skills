# FFmpeg Recipes

## Probe MP4

```powershell
ffprobe -v error -show_entries stream=codec_type,codec_name,width,height,r_frame_rate -show_entries format=duration -of json "output.mp4"
```

## Concat Still Frames With Durations

Use a concat list:

```text
file 'frames/scene_01.png'
duration 4
file 'frames/scene_02.png'
duration 5
file 'frames/scene_02.png'
```

Then:

```powershell
ffmpeg -y -f concat -safe 0 -i output/concat.txt -vsync vfr -pix_fmt yuv420p -r 24 output/silent.mp4
```

## Mux Voice Audio

```powershell
ffmpeg -y -i output/silent.mp4 -i audio/voice.mp3 -c:v copy -c:a aac -shortest output/with-voice.mp4
```

## Extract Preview Frame

```powershell
ffmpeg -y -ss 00:00:03 -i output/final.mp4 -frames:v 1 output/preview-frame.jpg
```

## Rules

- Keep silent, voiced, and final outputs as separate files.
- Use H.264/AAC MP4 for broad playback compatibility.
- Verify every final output with `scripts/probe-video.ps1`.
