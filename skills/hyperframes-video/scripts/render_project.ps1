param(
  [Parameter(Mandatory = $true)][string]$Project,
  [string]$Output,
  [ValidateSet("draft", "standard", "high")][string]$Quality = "high"
)

$ErrorActionPreference = "Stop"
$skillRoot = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$runner = Join-Path $skillRoot "scripts\hyperframes.ps1"
$projectPath = (Resolve-Path -LiteralPath $Project).Path
if (-not $Output) { $Output = Join-Path $projectPath "renders\final.mp4" }
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Output) | Out-Null

$checkRaw = (& powershell -ExecutionPolicy Bypass -File $runner check $projectPath --json 2>&1) | Out-String
$start = $checkRaw.IndexOf("{")
$end = $checkRaw.LastIndexOf("}")
if ($start -lt 0 -or $end -lt $start) { throw "HyperFrames check did not return JSON" }
$check = $checkRaw.Substring($start, $end - $start + 1) | ConvertFrom-Json
if ($check.lint.errorCount -gt 0 -or -not $check.runtime.ok -or -not $check.layout.ok) {
  $first = @($check.lint.findings + $check.runtime.findings + $check.layout.findings | Where-Object { $_.severity -eq "error" } | Select-Object -First 1)
  $detail = if ($first.Count) { " first=$($first[0].code): $($first[0].message)" } else { "" }
  throw "HyperFrames check failed: lint=$($check.lint.errorCount) runtime=$($check.runtime.errorCount) layout=$($check.layout.totalIssueCount)$detail"
}

$timer = [Diagnostics.Stopwatch]::StartNew()
$renderLogPath = Join-Path $projectPath "render.log"
$previousPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& powershell -ExecutionPolicy Bypass -File $runner render $projectPath --output $Output --quality $Quality --strict --workers 1 --quiet *> $renderLogPath
$renderExit = $LASTEXITCODE
$ErrorActionPreference = $previousPreference
if ($renderExit -ne 0) { throw "HyperFrames render failed; see $renderLogPath" }
$timer.Stop()

[pscustomobject]@{status="rendered";output=(Resolve-Path -LiteralPath $Output).Path;renderSeconds=[math]::Round($timer.Elapsed.TotalSeconds,3);contrastCheckPassed=$check.contrast.ok;log=$renderLogPath} | ConvertTo-Json -Compress
