@echo off
setlocal
cd /d "%~dp0"

set "PY="
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
if not defined PY if exist "..\venv\Scripts\python.exe" set "PY=..\venv\Scripts\python.exe"

if not defined PY (
    echo Creazione virtual environment locale .venv e installazione dipendenze...
    python -m venv .venv
    if errorlevel 1 (
        echo ERRORE: Python 3 non trovato nel PATH.
        pause
        exit /b 1
    )
    .venv\Scripts\pip install -r requirements.txt
    set "PY=.venv\Scripts\python.exe"
)

start "" "http://localhost:8090/"
"%PY%" server.py
pause
endlocal
