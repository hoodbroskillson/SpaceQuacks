@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist "Evidence\Storm\Flights\hard.npz" (
  echo Restore SpaceQuacks-Data-v1.zip first. See docs\DATA.md.
  exit /b 1
)
set PYTHONNOUSERSITE=1
where uv >nul 2>&1 || goto missing
where node >nul 2>&1 || goto missing
where npm >nul 2>&1 || goto missing
where g++ >nul 2>&1 || goto missing
if not exist ".venv\Scripts\python.exe" (
  uv venv .venv --python 3.12 || goto fail
)
uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || goto fail
call npm ci --no-fund --no-audit || goto fail
".venv\Scripts\python.exe" tools\restore.py --check || goto fail
".venv\Scripts\python.exe" research\project.py build || goto fail
echo Ready. Open Storm.html or SpaceQuacks.html.
exit /b 0
:missing
echo Install uv, Node.js with npm and a MinGW C++20 compiler named g++.
:fail
echo Setup could not finish. See the previous output and README.md.
exit /b 1
