<#
  One-command setup for a new Windows machine.

    powershell -ExecutionPolicy Bypass -File setup\setup.ps1              # core: venv + packages + models + skills
    powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -TTS         # + offline AI voices (Kokoro, Piper)
    powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -ML          # + .venv-ml with whisperX / pyannote (heavy)
    powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -All
    powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -Check       # only report what is missing

  Safe to re-run: every step skips what is already done.
#>
param([switch]$TTS, [switch]$ML, [switch]$All, [switch]$Check, [switch]$NoSkills, [switch]$NoSystem)

# Native tools (pip, git, npm) write progress to stderr; with "Stop" PowerShell 5.1 would abort on it.
# So: Continue, and check $LASTEXITCODE after each native step instead.
$ErrorActionPreference = "Continue"
$Kit = Split-Path -Parent $PSScriptRoot
Set-Location $Kit
if ($All) { $TTS = $true; $ML = $true }
$Py = Join-Path $Kit ".venv\Scripts\python.exe"

function Step($msg) { Write-Host ""; Write-Host "== $msg" -ForegroundColor Cyan }
function Has($exe) {
  $c = Get-Command $exe -ErrorAction SilentlyContinue | Select-Object -First 1
  # the Windows Store "python.exe" in WindowsApps is a stub that only opens the Store: treat it as missing
  return [bool]($c -and ($c.Source -notmatch "\\WindowsApps\\"))
}
function Fail($msg) { Write-Host "SETUP FAILED: $msg" -ForegroundColor Red; exit 1 }

# a real Python 3.10-3.12: prefer the py launcher, then python on PATH
function Get-BasePython {
  if (Has py) {
    foreach ($v in "3.11", "3.12", "3.10") {
      & py "-$v" -c "import sys" 2>$null
      if ($LASTEXITCODE -eq 0) { return @("py", "-$v") }
    }
  }
  if (Has python) {
    $ok = & python -c "import sys; print(int((3,10) <= sys.version_info[:2] <= (3,12)))" 2>$null
    if ($ok -eq "1") { return @("python") }
  }
  return $null
}
function Invoke-Base([string[]]$BaseCmd, [string[]]$More) {
  $exe = $BaseCmd[0]
  $rest = @()
  if ($BaseCmd.Count -gt 1) { $rest = $BaseCmd[1..($BaseCmd.Count - 1)] }
  & $exe @rest @More
}

if ($Check) {
  if (Test-Path $Py) { & $Py tools\doctor.py } else { $b = Get-BasePython; if ($b) { Invoke-Base $b @("tools\doctor.py") } }
  exit $LASTEXITCODE
}

Step "1/6 System tools (python 3.10-3.12, ffmpeg, node, git)"
$base = Get-BasePython
$need = @()
if (-not $base)        { $need += "Python.Python.3.11" }
if (-not (Has ffmpeg)) { $need += "Gyan.FFmpeg" }
if (-not (Has node))   { $need += "OpenJS.NodeJS.LTS" }
if (-not (Has git))    { $need += "Git.Git" }
if ($need.Count -gt 0) {
  if ($NoSystem -or -not (Has winget)) { Fail "missing: $($need -join ', '). Install them (winget install <id>) and re-run." }
  foreach ($id in $need) { winget install --id $id -e --accept-source-agreements --accept-package-agreements }
  Write-Host "Installed system tools. Open a NEW terminal so PATH updates, then re-run this script." -ForegroundColor Yellow
  exit 0
}
Invoke-Base $base @("--version"); ffmpeg -hide_banner -version | Select-Object -First 1; node --version; git --version

Step "2/6 Python venv (.venv) + core packages (pinned by setup\constraints.txt)"
if (-not (Test-Path $Py)) { Invoke-Base $base @("-m", "venv", ".venv"); if ($LASTEXITCODE -ne 0) { Fail "venv" } }
& $Py -m pip install --upgrade pip --quiet --disable-pip-version-check
& $Py -m pip install -r setup\requirements.txt -c setup\constraints.txt --disable-pip-version-check
if ($LASTEXITCODE -ne 0) { Fail "core pip install (see the message above)" }
if ($TTS) {
  & $Py -m pip install -r setup\requirements-tts.txt -c setup\constraints.txt --disable-pip-version-check
  if ($LASTEXITCODE -ne 0) { Write-Host "TTS packages failed (optional) - see the message above" -ForegroundColor Yellow }
}

Step "3/6 Models into models\ (whisper, face, denoise$(if($TTS){', tts'})$(if($ML){', ml'}))"
$margs = @("setup\download_models.py")
if ($TTS) { $margs += "--tts" }
if ($ML)  { $margs += "--ml" }
& $Py @margs
if ($LASTEXITCODE -ne 0) { Fail "model download (re-run to resume)" }

Step "4/6 Claude Code skills"
if (-not $NoSkills) { & $Py setup\install_skills.py; if ($LASTEXITCODE -ne 0) { Fail "skills" } } else { Write-Host "skipped (-NoSkills)" }

Step "5/6 Node tools (sculta 3D CLI)"
if (-not (Has sculta-3d)) { npm i -g sculta-3d; if ($LASTEXITCODE -ne 0) { Write-Host "sculta-3d install failed (optional)" -ForegroundColor Yellow } }
else { Write-Host "sculta-3d already installed" }
Write-Host "Remotion engines install per project: cd engines\remotion; npm install  (only when you use them)"

Step "6/6 Optional heavy extras"
if ($ML) {
  $PyML = Join-Path $Kit ".venv-ml\Scripts\python.exe"
  if (-not (Test-Path $PyML)) { Invoke-Base $base @("-m", "venv", ".venv-ml") }
  & $PyML -m pip install --upgrade pip --quiet --disable-pip-version-check
  & $PyML -m pip install -r setup\requirements-ml.txt --disable-pip-version-check
  if ($LASTEXITCODE -ne 0) { Write-Host ".venv-ml install failed (optional)" -ForegroundColor Yellow }
  Write-Host "Diarization (who speaks when) also needs HF_TOKEN + accepting https://hf.co/pyannote/speaker-diarization-3.1"
} else { Write-Host "skipped (add -ML for whisperX / pyannote)" }

Step "Check"
& $Py tools\doctor.py
Write-Host ""
Write-Host "Next: .venv\Scripts\python tools\selftest.py   (needs -TTS; proves everything works in ~1 min)"
