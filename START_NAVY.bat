@echo off
cd /d "%~dp0"
title NAVY
set PY=python
python -c "import sys" >nul 2>nul || set PY=py
%PY% -c "import sys" >nul 2>nul || goto :nopy
%PY% app.py
if errorlevel 1 pause
exit /b
:nopy
echo Python was not found. Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH".
pause
