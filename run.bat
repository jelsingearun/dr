@echo off
echo Activating virtual environment...
call .venv\Scripts\activate.bat
echo.
echo Starting Driver Drowsiness Detection System...
echo.
python main.py
pause
