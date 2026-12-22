@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m manager desktop
) else (
    py -3 -m manager desktop
)
if errorlevel 1 pause
