@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "logs" mkdir "logs"
set PYTHONUTF8=1
set PYTHONIOENCODING=utf-8
echo ===== %DATE% %TIME% ===== >> "logs\task_run.log"
"%~dp0.venv\Scripts\python.exe" -u "main.py" >> "logs\task_run.log" 2>&1
exit /b %ERRORLEVEL%
