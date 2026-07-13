param(
  [Parameter(Mandatory = $true)]
  [string]$Url
)

$ErrorActionPreference = "Stop"

$tool = Get-Command yt-dlp -ErrorAction SilentlyContinue
if (-not $tool) {
  throw "yt-dlp is not available on PATH."
}

& $tool.Source --dump-json --no-download $Url

