@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=.venv\Scripts\python.exe"
if not exist "%PYTHON%" set "PYTHON=python"
"%PYTHON%" -c "import jsonschema" 2>nul
if errorlevel 1 (
  echo First run the Python setup commands in README.md.
  echo To browse the read-only snapshot, open demo.html.
  pause
  exit /b 1
)
echo The demo runs in memory. Closing this window ends the session.
set "LANGFUSE_PUBLIC_KEY="
"%PYTHON%" server.py --mode demo --open
if errorlevel 1 pause
