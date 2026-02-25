# Activate virtual environment
& "$PSScriptRoot\.venv\Scripts\Activate.ps1"

# Start the application
Write-Host "`nStarting Driver Drowsiness Detection System...`n" -ForegroundColor Green
python main.py
