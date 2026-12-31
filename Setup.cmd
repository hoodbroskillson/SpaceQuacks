@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>&1 || goto missing
where g++ >nul 2>&1 || goto missing
where node >nul 2>&1 || goto missing
where npm >nul 2>&1 || goto missing
if not exist ".venv\Scripts\python.exe" (
  uv venv .venv --python 3.12 || goto fail
)
uv pip install --python ".venv\Scripts\python.exe" -r requirements.txt || goto fail
call npm ci --no-fund --no-audit || goto fail
".venv\Scripts\python.exe" sim\build.py || goto fail
".venv\Scripts\python.exe" sim\browser_build.py || goto fail
call npm run build || goto fail
".venv\Scripts\python.exe" sim\pack.py || goto fail
echo SpaceQuacks is ready. Open SpaceQuacks.html to fly and train offline.
exit /b 0
:missing
echo Install uv, Node.js with npm, and a MinGW toolchain with g++ on PATH.
:fail
echo Could not build the simulator. See README.md.
pause
exit /b 1
