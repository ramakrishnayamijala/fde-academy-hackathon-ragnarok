@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
 echo Missing .venv. Follow README.md to install Python dependencies.
 exit /b 1
)
".venv\Scripts\python.exe" local.py start
exit /b %errorlevel%
