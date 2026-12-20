@echo off
setlocal
cd /d "%~dp0"
if exist "config.cmd" call "config.cmd"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failed
)
if not exist ".venv\jarvis-installed" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto failed
  echo OK > ".venv\jarvis-installed"
)
".venv\Scripts\python.exe" -X utf8 -u lokal.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo Start fehlgeschlagen. Siehe Hinweise in docs\Fehlerbehebung.md
pause
exit /b 1
