# INTERVIEWMATE AI — Windows 11 Automated Setup Script
$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
Set-Location $RootDir

Write-Host "=================================================" -ForegroundColor Cyan
Write-Host "  INTERVIEWMATE AI - Local Setup (Windows 11)" -ForegroundColor Cyan
Write-Host "  Your Personal AI Interview Coach (Zero Paid APIs)" -ForegroundColor Cyan
Write-Host "=================================================" -ForegroundColor Cyan

# 1. Create .env from .env.example if missing
if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "[OK] Created .env from .env.example" -ForegroundColor Green
}

# 2. Setup Python virtual environment & backend dependencies
if (-not (Test-Path "backend\.venv")) {
    Write-Host "[INFO] Creating Python virtual environment in backend\.venv ..."
    python -m venv "backend\.venv"
}
& "backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "backend\.venv\Scripts\pip.exe" install -r "backend\requirements.txt"
Write-Host "[OK] Backend Python dependencies installed." -ForegroundColor Green

# 3. Install Frontend dependencies
Push-Location "frontend"
npm install
Pop-Location
Write-Host "[OK] Frontend Node dependencies installed." -ForegroundColor Green

# 4. Generate fictional sample resumes & JDs for testing
& "backend\.venv\Scripts\python.exe" "scripts\generate_sample_docs.py"

# 5. Check Ollama & recommended local model
$ollamaCmd = Get-Command ollama -ErrorAction SilentlyContinue
if ($null -eq $ollamaCmd) {
    Write-Host "[WARN] Ollama is NOT installed or not in PATH." -ForegroundColor Yellow
    Write-Host "       Download free Ollama for Windows: https://ollama.com/download" -ForegroundColor Yellow
    Write-Host "       After installing, run: ollama pull qwen2.5:3b" -ForegroundColor Yellow
} else {
    Write-Host "[OK] Ollama detected. Pulling recommended default model qwen2.5:3b ..." -ForegroundColor Green
    ollama pull qwen2.5:3b
}

# 6. Check optional Tesseract OCR
$tessCmd = Get-Command tesseract -ErrorAction SilentlyContinue
if ($null -eq $tessCmd -and -not (Test-Path "C:\Program Files\Tesseract-OCR\tesseract.exe")) {
    Write-Host "[INFO] Optional Tesseract OCR not detected (only needed for scanned image PDFs)." -ForegroundColor Gray
} else {
    Write-Host "[OK] Tesseract OCR detected." -ForegroundColor Green
}

Write-Host "`nSetup Complete! Run scripts\start_backend.bat and scripts\start_frontend.bat to launch." -ForegroundColor Cyan
