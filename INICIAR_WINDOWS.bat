@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Cree el entorno e instale requirements.txt siguiendo README.md.
  pause
  exit /b 1
)
if not exist ".env" (
  echo Configure .env siguiendo README.md.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" run.py
pause
