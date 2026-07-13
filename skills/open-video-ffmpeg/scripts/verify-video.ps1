param(
  [Parameter(Mandatory = $true)][string]$Path,
  [string]$OutputDirectory,
  [string]$WorkspaceRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$videoPath = (Resolve-Path -LiteralPath $Path).Path
$workspace = (Resolve-Path -LiteralPath $WorkspaceRoot).Path.TrimEnd('\')
if (-not $videoPath.StartsWith($workspace + "\", [StringComparison]::OrdinalIgnoreCase)) { throw "Video must stay inside $workspace" }
if (-not $OutputDirectory) { $OutputDirectory = Join-Path (Split-Path -Parent $videoPath) "..\..\qa" }
$outputPath = [IO.Path]::GetFullPath($OutputDirectory)
if (-not $outputPath.StartsWith($workspace + "\", [StringComparison]::OrdinalIgnoreCase)) { throw "Verification output must stay inside $workspace" }
$OutputDirectory = $outputPath
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$ffmpegBin = Join-Path (Split-Path -Parent $PSScriptRoot) "runtime\bin"
$ffmpeg = Join-Path $ffmpegBin "ffmpeg.exe"
$ffprobe = Join-Path $ffmpegBin "ffprobe.exe"
if (-not (Test-Path -LiteralPath $ffmpeg)) { $ffmpeg = (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue).Source }
if (-not (Test-Path -LiteralPath $ffprobe)) { $ffprobe = (Get-Command ffprobe.exe -ErrorAction SilentlyContinue).Source }
if (-not $ffmpeg -or -not $ffprobe) { throw "FFmpeg and ffprobe must be on PATH or under runtime/bin" }

$probe = (& $ffprobe -v error -show_entries format=duration,size -show_entries stream=index,codec_name,codec_type,width,height,r_frame_rate,sample_rate,channels -of json $videoPath) | ConvertFrom-Json
$video = $probe.streams | Where-Object codec_type -eq "video" | Select-Object -First 1
$audio = $probe.streams | Where-Object codec_type -eq "audio" | Select-Object -First 1
if (-not $video -or -not $audio) { throw "Final video must contain video and audio streams" }

$timer = [Diagnostics.Stopwatch]::StartNew()
& $ffmpeg -v error -i $videoPath -f null NUL
if ($LASTEXITCODE -ne 0) { throw "Full video decode failed" }
$timer.Stop()

$duration = [double]::Parse($probe.format.duration, [Globalization.CultureInfo]::InvariantCulture)
$frame = Join-Path $OutputDirectory "verification-frame.png"
& $ffmpeg -y -v error -ss ([math]::Max(0.1, $duration / 2)) -i $videoPath -frames:v 1 $frame
if ($LASTEXITCODE -ne 0 -or (Get-Item -LiteralPath $frame).Length -lt 1000) { throw "Verification frame extraction failed" }

$result = [ordered]@{status="passed";video=$videoPath;durationSeconds=$duration;width=$video.width;height=$video.height;fps=$video.r_frame_rate;videoCodec=$video.codec_name;audioCodec=$audio.codec_name;sampleRate=$audio.sample_rate;channels=$audio.channels;decodeSeconds=[math]::Round($timer.Elapsed.TotalSeconds,3);verificationFrame=$frame}
$verification = Join-Path $OutputDirectory "verification.json"
$result | ConvertTo-Json | Set-Content -LiteralPath $verification -Encoding UTF8
$result.verification = $verification
$result | ConvertTo-Json -Compress
