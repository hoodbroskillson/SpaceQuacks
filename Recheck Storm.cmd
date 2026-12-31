@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist ".venv\Scripts\python.exe" (
  echo Please run Setup Storm.cmd in the source directory first.
  exit /b 1
)
".venv\Scripts\python.exe" research\project.py check %*
exit /b %errorlevel%
