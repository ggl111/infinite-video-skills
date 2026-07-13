param(
  [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"

$creationName = [string][char]0x521B + [string][char]0x4F5C
$creationRoot = Join-Path (Join-Path $ProjectRoot "creation") $creationName
if (-not (Test-Path -LiteralPath $creationRoot)) {
  throw "Missing creation root: $creationRoot"
}

Get-ChildItem -LiteralPath $creationRoot -Recurse -File -Force |
  Where-Object {
    $_.Name -in @("package.json", "index.html", "vite.config.ts", "vite.config.js") -or
    $_.FullName -match "\\presentation\\"
  } |
  Select-Object FullName
