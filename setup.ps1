# PTE Master - one-time setup on Windows 10/11 (needs Python 3.12+ and Node.js; an NVIDIA GPU makes scoring fast).
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

Write-Host "1/6 Python packages..."
python -m pip install --upgrade pip
python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
python -m pip install -r requirements.txt

Write-Host "2/6 Voice model (Kokoro TTS)..."
New-Item -ItemType Directory -Force models | Out-Null
$base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"
foreach ($f in "kokoro-v1.0.onnx", "voices-v1.0.bin") {
  if (-not (Test-Path "models\$f")) { Invoke-WebRequest "$base/$f" -OutFile "models\$f" }
}

Write-Host "3/6 Local AI examiner (Ollama + gemma3:4b)..."
if (-not (Get-Command ollama -ErrorAction SilentlyContinue) -and -not (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe")) {
  winget install -e --id Ollama.Ollama --accept-source-agreements --accept-package-agreements
}
$ollama = if (Test-Path "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe") { "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe" } else { "ollama" }
& $ollama pull gemma3:4b

Write-Host "4/6 Desktop app (Electron)..."
Push-Location app; npm install; Pop-Location

Write-Host "5/6 Question audio (takes a while the first time)..."
python content\build_bank.py
python content\merge_extra.py --audio

Write-Host "6/6 Desktop shortcut..."
$ws = New-Object -ComObject WScript.Shell
$lnk = $ws.CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\PTE Master.lnk")
$lnk.TargetPath = "$root\app\node_modules\electron\dist\electron.exe"
$lnk.Arguments = "`"$root\app`""
$lnk.WorkingDirectory = "$root\app"
$lnk.IconLocation = "$root\app\icon.ico"
$lnk.Save()
Write-Host "Done. Open 'PTE Master' from your desktop."
