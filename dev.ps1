$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"

$BackendPython = Join-Path $BackendDir ".venv\Scripts\python.exe"
if (-not (Test-Path $BackendPython)) {
  Write-Host "Creating Python virtual environment..."
  python -m venv (Join-Path $BackendDir ".venv")
  & (Join-Path $BackendDir ".venv\Scripts\pip.exe") install -r (Join-Path $BackendDir "requirements.txt")
}

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
  Write-Host "Installing frontend dependencies..."
  Push-Location $FrontendDir
  npm install
  Pop-Location
}

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..."
$BackendProc = Start-Process -FilePath $BackendPython -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000", "--reload" -WorkingDirectory $BackendDir -PassThru

Write-Host "Starting Next.js frontend on http://127.0.0.1:3000 ..."
try {
  Push-Location $FrontendDir
  npm run dev
} finally {
  Pop-Location
  if ($BackendProc -and -not $BackendProc.HasExited) {
    Stop-Process -Id $BackendProc.Id -Force
  }
}
