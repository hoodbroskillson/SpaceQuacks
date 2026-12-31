@echo off
setlocal
cd /d "%~dp0"
if not exist "Storm.html" (
  echo Build the offline lab with Setup Storm.cmd first.
  pause
  exit /b 1
)
start "" "%~dp0Storm.html"
