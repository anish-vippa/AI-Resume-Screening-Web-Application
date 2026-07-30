@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Creating a virtual environment...
    py -m venv .venv
)

echo Installing required packages...
".venv\Scripts\python.exe" -m pip install -r requirements.txt

echo.
echo TalentMatch is starting at http://127.0.0.1:5000
echo Keep this window open while using the app.
echo.
".venv\Scripts\python.exe" Backend\app.py
