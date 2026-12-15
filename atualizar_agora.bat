@echo off
chcp 65001 >nul
cd /d "%~dp0"
".venv\Scripts\python.exe" main.py --saida saida %*
echo.
echo Busca concluida. Recarregue o site em http://localhost:8787
pause
