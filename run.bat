@echo off
cd /d "%~dp0"
start "" "http://localhost:8090/"
"..\venv\Scripts\python.exe" server.py
