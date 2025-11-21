# Kill any existing python server instances (optional, but good for cleanup)
try {
    Stop-Process -Name "python" -ErrorAction SilentlyContinue
} catch {
    # Ignore if no process found
}

# Start the Flask server in a new window
Write-Host "Starting Translation Server..."
Start-Process python -ArgumentList "server.py" -WindowStyle Minimized

# Wait a moment for the server to initialize
Start-Sleep -Seconds 2

# Open the Web UI in the default browser
$htmlPath = Join-Path $PSScriptRoot "subtitle_translator.html"
Write-Host "Opening Web Interface: $htmlPath"
Start-Process $htmlPath

Write-Host "Application started!"
Write-Host "The server is running in the background. Close the Python window to stop it."
