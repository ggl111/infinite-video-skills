[CmdletBinding(PositionalBinding = $false)]
param(
  [Parameter(Position = 0, ValueFromRemainingArguments = $true)]
  [string[]]$Arguments
)

$ErrorActionPreference = "Stop"
$node = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
$runtime = Join-Path (Split-Path -Parent $PSScriptRoot) "runtime"
$cli = Join-Path $runtime "node_modules\hyperframes\dist\cli.js"
$skillsRoot = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$ffmpegBin = Join-Path $skillsRoot "open-video-ffmpeg\runtime\bin"
$ffmpeg = Join-Path $ffmpegBin "ffmpeg.exe"
if (-not (Test-Path -LiteralPath $ffmpeg)) {
  $ffmpeg = (Get-Command ffmpeg.exe -ErrorAction SilentlyContinue).Source
  if ($ffmpeg) { $ffmpegBin = Split-Path -Parent $ffmpeg }
}
$chrome = $env:HYPERFRAMES_BROWSER_PATH
if (-not $chrome) { $chrome = (Get-Command chrome.exe -ErrorAction SilentlyContinue).Source }
if (-not $chrome) { $chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe" }

if (-not $node -or -not (Test-Path -LiteralPath $node)) { throw "Missing Node runtime; install Node.js 22+ on PATH" }
if (-not (Test-Path -LiteralPath $cli)) { throw "Missing HyperFrames CLI: $cli" }
if (-not (Test-Path -LiteralPath $ffmpeg)) { throw "Missing FFmpeg; install it on PATH or under open-video-ffmpeg/runtime/bin" }
if (-not (Test-Path -LiteralPath $chrome)) { throw "Missing Chrome: $chrome" }

$env:PATH = "$ffmpegBin;$env:PATH"
$env:HYPERFRAMES_BROWSER_PATH = $chrome
$env:HYPERFRAMES_NO_TELEMETRY = "1"
& $node $cli @Arguments
exit $LASTEXITCODE
