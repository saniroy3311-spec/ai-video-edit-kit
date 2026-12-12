<#
  Runs one pipeline step without freezing the 8 GB laptop.
  - Waits until enough RAM is available before starting.
  - Runs at BelowNormal priority (child processes such as Chrome/ffmpeg inherit it).
  - Caps math-library threads at 2 and sends temp files to D: (work\tmp), never C:.
  - Watchdog: if available RAM stays critically low, kills the step instead of letting
    Windows thrash and freeze. Steps are resumable, so just re-run after closing apps.
  - Logs to work\logs\<Name>.log; writes work\state\<Name>.done so a re-run skips it.

  Example:
    .\tools\safe.ps1 -Name transcribe -Exe python -ArgList 'work\transcribe.py'
#>
param(
  [Parameter(Mandatory)][string]$Name,
  [Parameter(Mandatory)][string]$Exe,
  [string[]]$ArgList = @(),
  [string]$WorkDir = "",
  [int]$MinFreeMB = 1400,      # RAM needed before the step may start
  [int]$CriticalMB = 350,      # below this for $CriticalSec -> abort the step
  [int]$CriticalSec = 12,
  [int]$MaxWaitMin = 15,
  [ValidateSet("BelowNormal", "Normal")][string]$Priority = "BelowNormal",
  [switch]$Force
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
if (-not $WorkDir) { $WorkDir = $Root }
$LogDir = Join-Path $Root "work\logs"
$StateDir = Join-Path $Root "work\state"
$TmpDir = Join-Path $Root "work\tmp"
foreach ($d in $LogDir, $StateDir, $TmpDir) { New-Item -ItemType Directory -Force $d | Out-Null }

$DoneFile = Join-Path $StateDir "$Name.done"
if ((Test-Path $DoneFile) -and -not $Force) {
  Write-Host "[safe] '$Name' already done - skipping (use -Force to redo)."
  exit 0
}

function Get-AvailMB { [int](Get-CimInstance Win32_PerfFormattedData_PerfOS_Memory).AvailableMBytes }

# 1. Wait for RAM
$deadline = (Get-Date).AddMinutes($MaxWaitMin)
while ((Get-AvailMB) -lt $MinFreeMB) {
  if ((Get-Date) -gt $deadline) {
    Write-Host "[safe] Not enough free RAM for '$Name' (need $MinFreeMB MB, have $(Get-AvailMB) MB). Close Chrome tabs/apps and re-run."
    exit 98
  }
  Write-Host "[safe] Waiting for RAM: $(Get-AvailMB) MB available, need $MinFreeMB MB ..."
  Start-Sleep -Seconds 5
}

# 2. Lightweight environment for every child process
$env:TEMP = $TmpDir; $env:TMP = $TmpDir
$env:OMP_NUM_THREADS = "2"; $env:MKL_NUM_THREADS = "2"; $env:OPENBLAS_NUM_THREADS = "2"
$env:NUMEXPR_NUM_THREADS = "2"; $env:CT2_INTER_THREADS = "1"
$env:PYTHONUNBUFFERED = "1"

$Log = Join-Path $LogDir "$Name.log"
$ErrLog = Join-Path $LogDir "$Name.err.log"
Write-Host "[safe] Starting '$Name' (RAM available: $(Get-AvailMB) MB). Log: $Log"

$p = Start-Process -FilePath $Exe -ArgumentList $ArgList -WorkingDirectory $WorkDir `
  -RedirectStandardOutput $Log -RedirectStandardError $ErrLog -NoNewWindow -PassThru
$null = $p.Handle  # cache the handle, otherwise ExitCode can come back empty
try { $p.PriorityClass = [System.Diagnostics.ProcessPriorityClass]::$Priority } catch {}

# 3. Watchdog
$lowSince = $null
while (-not $p.HasExited) {
  Start-Sleep -Seconds 2
  $avail = Get-AvailMB
  if ($avail -lt $CriticalMB) {
    if (-not $lowSince) { $lowSince = Get-Date }
    elseif (((Get-Date) - $lowSince).TotalSeconds -ge $CriticalSec) {
      Write-Host "[safe] RAM critically low ($avail MB) for $CriticalSec s - stopping '$Name' to protect the laptop."
      & taskkill /T /F /PID $p.Id 2>&1 | Out-Null
      exit 99
    }
  } else { $lowSince = $null }
}
$p.WaitForExit()

if ($p.ExitCode -eq 0) {
  Set-Content -Path $DoneFile -Value (Get-Date -Format s) -Encoding utf8
  Write-Host "[safe] '$Name' finished OK."
} else {
  Write-Host "[safe] '$Name' failed (exit $($p.ExitCode)). Last log lines:"
  Get-Content $ErrLog -Tail 15 -ErrorAction SilentlyContinue
  Get-Content $Log -Tail 10 -ErrorAction SilentlyContinue
}
exit $p.ExitCode
