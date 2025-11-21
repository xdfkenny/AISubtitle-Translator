# AI Subtitle Translator - Startup Script
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "AI Subtitle Translator" -ForegroundColor Cyan
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""

# Check if Python is available
Write-Host "Checking Python installation..." -ForegroundColor Yellow
try {
    $pythonVersion = python --version 2>&1
    Write-Host "✓ Found: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://www.python.org/" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

# Kill any existing python server instances on port 5000
Write-Host ""
Write-Host "Cleaning up existing server instances..." -ForegroundColor Yellow
try {
    $existingProcesses = Get-NetTCPConnection -LocalPort 5000 -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique
    if ($existingProcesses) {
        foreach ($pid in $existingProcesses) {
            Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue
        }
        Write-Host "✓ Stopped existing server" -ForegroundColor Green
        Start-Sleep -Seconds 1
    }
} catch {
    # Ignore if no process found or if Get-NetTCPConnection is not available
}

# Start the Flask server in a new window
Write-Host ""
Write-Host "Starting Translation Server..." -ForegroundColor Yellow
$serverProcess = Start-Process python -ArgumentList "server.py" -WindowStyle Normal -PassThru -WorkingDirectory $PSScriptRoot

# Wait for the server to initialize and verify it's running
Write-Host "Waiting for server to start..." -ForegroundColor Yellow
$maxAttempts = 10
$attempt = 0
$serverReady = $false

while ($attempt -lt $maxAttempts -and -not $serverReady) {
    Start-Sleep -Seconds 1
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:5000/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $serverReady = $true
        }
    } catch {
        $attempt++
    }
}

if ($serverReady) {
    Write-Host "✓ Server is running on http://127.0.0.1:5000" -ForegroundColor Green
} else {
    Write-Host "✗ Warning: Server may not have started correctly" -ForegroundColor Yellow
    Write-Host "Check the server window for error messages" -ForegroundColor Yellow
}

# Open the Web UI in the default browser
Write-Host ""
Write-Host "Opening Web Interface..." -ForegroundColor Yellow
$htmlPath = Join-Path $PSScriptRoot "subtitle_translator.html"
if (Test-Path $htmlPath) {
    Start-Process $htmlPath
    Write-Host "✓ Web interface opened" -ForegroundColor Green
} else {
    Write-Host "✗ Error: subtitle_translator.html not found" -ForegroundColor Red
    Write-Host "Expected path: $htmlPath" -ForegroundColor Red
}

Write-Host ""
Write-Host "==================================" -ForegroundColor Cyan
Write-Host "Application Started Successfully!" -ForegroundColor Green
Write-Host "==================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Server is running at: http://127.0.0.1:5000" -ForegroundColor White
Write-Host "To stop the server, close the Python window or press Ctrl+C in it" -ForegroundColor White
Write-Host ""
