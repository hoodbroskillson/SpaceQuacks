@echo off
setlocal
cd /d "%~dp0"
if not exist "SpaceQuacks.html" (
  echo Run Setup.cmd to build the offline simulator from source.
  pause
  exit /b 1
)
start "" "%~dp0SpaceQuacks.html"
