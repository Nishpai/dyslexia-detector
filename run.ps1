# Run frontend and backend together (PowerShell)
# Backend: Python 3 (FastAPI). Frontend: Node (Vite).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host "Installing dependencies if needed..."
Set-Location backend; pip3 install -r requirements.txt -q; Set-Location $Root
Set-Location frontend; npm install; Set-Location $Root

Write-Host "Starting backend (Python 3) in a new window (http://localhost:3001)..."
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$Root\backend'; python3 -m uvicorn main:app --reload --port 3001"

Write-Host "Starting frontend (http://localhost:5173)..."
Set-Location "$Root\frontend"
npm run dev
