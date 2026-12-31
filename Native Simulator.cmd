@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "sim\flight.dll" goto setup
if not exist "web\flight.js" goto setup
".venv\Scripts\python.exe" sim\serve.py --open
if errorlevel 1 pause
exit /b
:setup
echo Run Setup.cmd once to prepare the native trainer.
pause
exit /b 1
