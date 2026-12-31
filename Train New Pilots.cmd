@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto setup
if not exist "sim\flight.dll" goto setup
".venv\Scripts\python.exe" -u sim\launch.py
if errorlevel 1 echo Training stopped. Finished generations are in the runs folder.
pause
exit /b
:setup
echo Run Setup.cmd once to prepare the native trainer.
pause
exit /b 1
