$ErrorActionPreference = "Stop"

$tool = Get-Command yt-dlp -ErrorAction SilentlyContinue
if (-not $tool) {
  throw "yt-dlp is not available on PATH."
}

[PSCustomObject]@{
  available = $true
  source = $tool.Source
  version = (& $tool.Source --version)
} | ConvertTo-Json

