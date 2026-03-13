@echo off
setlocal
set "ROOT=%~dp0"
set "VENV_PY=%ROOT%.venv\Scripts\python.exe"

if not exist "%VENV_PY%" (
	echo [ERROR] Virtual environment not found at: %VENV_PY%
	echo Run: python -m venv .venv
	pause
	exit /b 1
)

echo Using virtual environment Python:
echo %VENV_PY%
echo.
echo Starting Driver Drowsiness Detection System...
echo.
"%VENV_PY%" "%ROOT%main.py"
pause
