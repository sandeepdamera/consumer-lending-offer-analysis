# Start FastAPI backend and Vite frontend; press Ctrl+C to stop both.
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$python = Join-Path $Root ".venv\Scripts\python.exe"
$npm = "npm"

if (-not (Test-Path $python)) {
    Write-Error "Python venv not found at $python. Run: py -3.12 -m venv .venv"
}

Write-Host "Initializing database and study tables..."
& $python -c "from lending_analysis.services.db import init_database; init_database()"

$backend = Start-Process -FilePath $python -ArgumentList "-m", "lending_analysis.api.server" -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 2

$frontendDir = Join-Path $Root "frontend"
$frontend = Start-Process -FilePath $npm -ArgumentList "run", "dev", "--", "--host", "127.0.0.1" -WorkingDirectory $frontendDir -PassThru -WindowStyle Hidden
Start-Sleep -Seconds 3

Write-Host ""
Write-Host "Lending Offer Analytics is running"
Write-Host "  Dashboard: http://127.0.0.1:5173/"
Write-Host "  API docs:  http://127.0.0.1:8000/docs"
Write-Host ""
Write-Host "Press Ctrl+C to stop."

try {
    Wait-Process -Id $backend.Id, $frontend.Id
} finally {
    if (-not $backend.HasExited) { Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue }
    if (-not $frontend.HasExited) { Stop-Process -Id $frontend.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "Stopped backend and frontend."
}