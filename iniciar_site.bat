@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist logs mkdir logs
start "" ".venv\Scripts\pythonw.exe" servidor.py --host 0.0.0.0 --port 8787
timeout /t 2 /nobreak >nul
start "" "http://localhost:8787"
