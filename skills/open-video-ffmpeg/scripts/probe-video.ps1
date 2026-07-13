param(
  [Parameter(Mandatory = $true)]
  [string]$Path
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Path)) {
  throw "Video file does not exist: $Path"
}

$ffprobe = Join-Path (Split-Path -Parent $PSScriptRoot) "runtime\bin\ffprobe.exe"
if (-not (Test-Path -LiteralPath $ffprobe)) { $ffprobe = (Get-Command ffprobe.exe -ErrorAction SilentlyContinue).Source }
if (-not $ffprobe) { throw "ffprobe must be on PATH or under runtime/bin" }
if (-not (Test-Path -LiteralPath $ffprobe)) { throw "Bundled ffprobe is missing: $ffprobe" }

& $ffprobe -v error `
  -show_entries stream=index,codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels `
  -show_entries format=duration,format_name,size,bit_rate `
  -of json `
  $Path
