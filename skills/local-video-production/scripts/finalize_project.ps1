param([Parameter(Mandatory = $true)][string]$Manifest)

$ErrorActionPreference = "Stop"
$skillRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$skillsRoot = Split-Path -Parent $skillRoot
$manifestPath = (Resolve-Path -LiteralPath $Manifest).Path
$workspace = (Resolve-Path -LiteralPath (Split-Path -Parent $skillsRoot)).Path
if (-not $manifestPath.StartsWith($workspace + "\", [StringComparison]::OrdinalIgnoreCase)) { throw "Manifest must stay inside $workspace" }
$job = Get-Content -LiteralPath $manifestPath -Encoding UTF8 -Raw | ConvertFrom-Json

$node = (Get-Command node.exe -ErrorAction SilentlyContinue).Source
if (-not $node -or -not (Test-Path -LiteralPath $node)) { throw "Node runtime is missing" }
$validator = Join-Path $skillsRoot "open-video-web-stage\scripts\validate-scenes.mjs"
$sceneFiles = @($job.scenes | ForEach-Object { $_.source })
$validation = (& $node $validator @sceneFiles 2>&1) | Out-String
if ($LASTEXITCODE -ne 0) { throw "Scene validation failed" }

$assembler = Join-Path $skillsRoot "hyperframes-video\scripts\assemble_video.py"
$assembleRaw = (& python $assembler --manifest $manifestPath 2>&1) | Out-String
if ($LASTEXITCODE -ne 0) { throw "Video assembly Skill failed: $assembleRaw" }
$assembled = $assembleRaw | ConvertFrom-Json
$renderer = Join-Path $skillsRoot "hyperframes-video\scripts\render_project.ps1"
$renderRaw = (& powershell -ExecutionPolicy Bypass -File $renderer -Project $assembled.videoDir 2>&1) | Out-String
if ($LASTEXITCODE -ne 0) { throw "Video render Skill failed: $renderRaw" }
$rendered = $renderRaw | ConvertFrom-Json
if (-not $rendered.output) { throw "Video render Skill returned no output" }
$verifier = Join-Path $skillsRoot "open-video-ffmpeg\scripts\verify-video.ps1"
$verifyRaw = (& powershell -ExecutionPolicy Bypass -File $verifier -Path $rendered.output -OutputDirectory (Join-Path $assembled.project "qa") 2>&1) | Out-String
if ($LASTEXITCODE -ne 0) { throw "FFmpeg verification Skill failed: $verifyRaw" }
$verified = $verifyRaw | ConvertFrom-Json
if ($verified.status -ne "passed") { throw "FFmpeg verification Skill did not pass" }

[pscustomobject]@{status="passed";manifest=$manifestPath;assembled=$assembled;rendered=$rendered;verified=$verified} | ConvertTo-Json -Depth 8
