@echo off
cd /d "%~dp0"
title NAVY
set PY=python
where python >nul 2>nul || set PY=py
if not exist .venv\Scripts\python.exe (
  echo Preparing NAVY, first time only...
  %PY% -m venv .venv || goto :nopy
)
.venv\Scripts\python.exe -c "import flask, requests, tzdata" 2>nul || .venv\Scripts\python.exe -m pip install -r requirements.txt || goto :err
.venv\Scripts\python.exe run.py
pause
exit /b
:nopy
echo Python was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
exit /b 1
:err
echo Installation failed. Check your internet connection and try again.
pause
