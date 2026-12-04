# PTE Master - downloads everything the app needs, chosen for THIS computer.
# Run by the installer after the files are copied. Safe to run again (Start menu: "PTE Master - repair / re-download models").
param([switch]$Quiet, [switch]$CheckOnly)
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
Set-Location $root
New-Item -ItemType Directory -Force "$root\data", "$root\models", "$root\data\downloads" | Out-Null
try { Start-Transcript -Path "$root\data\setup.log" -Append | Out-Null } catch {}
$Host.UI.RawUI.WindowTitle = "PTE Master - setting up for your computer"
trap {
  Write-Host ""; Write-Host "Setup stopped: $_" -ForegroundColor Red
  Write-Host "Fix the problem (usually the internet connection or disk space), then run 'PTE Master - repair / re-download models' from the Start menu." -ForegroundColor Yellow
  try { Stop-Transcript | Out-Null } catch {}
  if (-not $Quiet) { Read-Host "Press Enter to close" }
  exit 1
}

function Step($n, $text) { Write-Host ""; Write-Host "[$n/7] $text" -ForegroundColor Cyan }
function Fetch($url, $out) {
  if (Test-Path $out) { return }
  Write-Host "  downloading $(Split-Path -Leaf $out) ..."
  & curl.exe -L --fail --retry 3 --progress-bar -o "$out.part" $url
  if ($LASTEXITCODE -ne 0) { throw "Download failed: $url (check your internet connection and run setup again)" }
  Move-Item -Force "$out.part" $out
}

Write-Host "==============================================================" -ForegroundColor Green
Write-Host "  PTE Master setup: this downloads the speech checker, voices" -ForegroundColor Green
Write-Host "  and the local AI examiner (about 3-8 GB, one time only)." -ForegroundColor Green
Write-Host "  Keep this window open. It can take 10-40 minutes." -ForegroundColor Green
Write-Host "==============================================================" -ForegroundColor Green

# ---------------------------------------------------------------- 1. check the computer
Step 1 "Checking your computer"
$ramGB = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB)
$cores = (Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfLogicalProcessors -Sum).Sum
$gpuName = ""; $vramMB = 0
$smi = (Get-Command nvidia-smi -ErrorAction SilentlyContinue).Source
if (-not $smi -and (Test-Path "C:\Windows\System32\nvidia-smi.exe")) { $smi = "C:\Windows\System32\nvidia-smi.exe" }
if ($smi) {
  try {
    $line = (& $smi --query-gpu=name,memory.total --format=csv,noheader,nounits | Select-Object -First 1)
    $parts = $line.Split(","); $gpuName = $parts[0].Trim(); $vramMB = [int]$parts[1].Trim()
  } catch {}
}
$drive = (Get-Item $root).PSDrive
$freeGB = [math]::Round($drive.Free / 1GB)

if ($vramMB -ge 6000) {
  $tier = "high"; $device = "cuda"; $whisper = "medium.en"; $compute = "float16"; $llm = "gemma3:4b"
  $speed = "FAST: your NVIDIA graphics card does the work. Speaking scores in about 1 second."
} elseif ($vramMB -ge 3500) {
  $tier = "mid"; $device = "cuda"; $whisper = "small.en"; $compute = "float16"
  $llm = $(if ($ramGB -ge 16) { "gemma3:4b" } else { "gemma3:1b" })
  $speed = "GOOD: your graphics card helps. Speaking scores in 1-3 seconds."
} else {
  $tier = "cpu"; $device = "cpu"; $compute = "int8"
  $whisper = $(if ($ramGB -ge 8) { "small.en" } else { "base.en" })
  $llm = $(if ($ramGB -ge 16) { "gemma3:4b" } else { "gemma3:1b" })
  $speed = "STANDARD: no NVIDIA graphics card, so the processor does the work. Speaking scores take 3-10 seconds and AI feedback 20-60 seconds."
}
$needGB = $(if ($device -eq "cuda") { 9 } else { 5 })
Write-Host "  Memory: $ramGB GB   Processor threads: $cores   Free disk: $freeGB GB"
Write-Host "  Graphics: $(if ($gpuName) { "$gpuName ($vramMB MB)" } else { 'no NVIDIA graphics card found' })"
Write-Host "  Plan: speech checker '$whisper' on $device, AI examiner '$llm'"
Write-Host "  $speed" -ForegroundColor Yellow
if ($freeGB -lt $needGB) { Write-Host "  WARNING: about $needGB GB of free disk space is needed; you have $freeGB GB." -ForegroundColor Red }

if ($CheckOnly) { try { Stop-Transcript | Out-Null } catch {}; exit 0 }
$cfg = [ordered]@{ tier = $tier; device = $device; whisper_model = $whisper; whisper_compute = $compute; llm_model = $llm
  pc = [ordered]@{ ram_gb = $ramGB; threads = $cores; gpu = $gpuName; vram_mb = $vramMB }; speed = $speed; set_at = (Get-Date).ToString("s") }
$cfg | ConvertTo-Json -Depth 4 | Set-Content -Encoding utf8 "$root\config.json"

# ---------------------------------------------------------------- 2. private Python
Step 2 "Python (private copy, only for PTE Master)"
$py = "$root\python\python.exe"
if (-not (Test-Path $py)) {
  $inst = "$root\data\downloads\python-3.12.10-amd64.exe"
  Fetch "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe" $inst
  Write-Host "  installing Python ..."
  $p = Start-Process -Wait -PassThru $inst -ArgumentList "/quiet", "InstallAllUsers=0", "TargetDir=`"$root\python`"", "Include_launcher=0", "PrependPath=0", "Include_test=0", "Include_doc=0", "Shortcuts=0", "AssociateFiles=0"
  if (-not (Test-Path $py)) { throw "Python could not be installed (code $($p.ExitCode))." }
}
& $py -m pip install --upgrade pip --quiet --no-warn-script-location

# ---------------------------------------------------------------- 3. packages
Step 3 "Speech-checking packages (the biggest download)"
if ($device -eq "cuda") {
  & $py -m pip install torch --index-url https://download.pytorch.org/whl/cu128 --no-warn-script-location
  & $py -m pip install nvidia-cublas-cu12 nvidia-cudnn-cu12 --no-warn-script-location
} else {
  & $py -m pip install torch --index-url https://download.pytorch.org/whl/cpu --no-warn-script-location
}
if ($LASTEXITCODE -ne 0) { throw "Installing torch failed." }
& $py -m pip install -r "$root\requirements-runtime.txt" --no-warn-script-location
if ($LASTEXITCODE -ne 0) { throw "Installing packages failed." }

# ---------------------------------------------------------------- 4. voices
Step 4 "Voices (Kokoro)"
$base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
foreach ($f in "kokoro-v1.0.onnx", "voices-v1.0.bin") { Fetch "$base/$f" "$root\models\$f" }

# ---------------------------------------------------------------- 5. speech + sound models
Step 5 "Speech recogniser ($whisper) and sound-by-sound model"
$env:PYTHONUTF8 = "1"
# models go into PTE Master's own folder as plain files (no shared cache, no links), so other apps cannot break them
$wdir = "$root\models\whisper-$whisper"; $pdir = "$root\models\wav2vec2-espeak"
& $py -c "import sys; from huggingface_hub import snapshot_download as s; s('Systran/faster-whisper-'+sys.argv[1], local_dir=sys.argv[2], allow_patterns=['*.json','*.bin','*.txt']); print('  speech recogniser downloaded')" $whisper $wdir
if ($LASTEXITCODE -ne 0) { throw "Downloading the speech recogniser failed." }
& $py -c "import sys; from huggingface_hub import snapshot_download as s; s('facebook/wav2vec2-lv-60-espeak-cv-ft', local_dir=sys.argv[1], allow_patterns=['*.json','*.bin']); print('  sound model downloaded')" $pdir
if ($LASTEXITCODE -ne 0) { throw "Downloading the sound model failed." }
& $py -c "import sys; from faster_whisper import WhisperModel; WhisperModel(sys.argv[1], device='cpu', compute_type='int8'); from transformers import Wav2Vec2ForCTC; Wav2Vec2ForCTC.from_pretrained(sys.argv[2]); print('  both models load correctly')" $wdir $pdir
if ($LASTEXITCODE -ne 0) { throw "The speech models were downloaded but do not load. Run repair to download them again." }

# ---------------------------------------------------------------- 6. AI examiner
Step 6 "Local AI examiner (Ollama + $llm)"
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Test-Path $ollama)) {
  $o = (Get-Command ollama -ErrorAction SilentlyContinue).Source
  if ($o) { $ollama = $o } else {
    $oi = "$root\data\downloads\OllamaSetup.exe"
    Fetch "https://ollama.com/download/OllamaSetup.exe" $oi
    Write-Host "  installing Ollama ..."
    Start-Process -Wait $oi -ArgumentList "/VERYSILENT", "/NORESTART", "/SUPPRESSMSGBOXES"
  }
}
if (Test-Path $ollama) {
  try { Invoke-WebRequest -UseBasicParsing http://127.0.0.1:11434/api/version -TimeoutSec 2 | Out-Null }
  catch { Start-Process $ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep 4 }
  & $ollama pull $llm
} else {
  Write-Host "  Ollama could not be installed. The app still works; AI content marking will be off." -ForegroundColor Red
}

# ---------------------------------------------------------------- 7. done
Step 7 "Finishing"
Get-ChildItem "$root\data\downloads" -Filter *.exe -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
Write-Host ""
Write-Host "All done! Open 'PTE Master' from your desktop or Start menu." -ForegroundColor Green
Write-Host $speed -ForegroundColor Yellow
try { Stop-Transcript | Out-Null } catch {}
if (-not $Quiet) { Read-Host "Press Enter to close this window" }
