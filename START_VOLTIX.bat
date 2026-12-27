@echo off
title Voltix Bot
cd /d "%~dp0"
echo ========================================
echo             VOLTIX BOT
echo ========================================
where py >nul 2>nul
if errorlevel 1 (
  echo Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
  echo During installation, select "Add Python to PATH".
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating the Voltix environment...
  py -m venv .venv
  if errorlevel 1 goto failed
)
call ".venv\Scripts\activate.bat"
echo Installing required packages...
py -m pip install -r requirements.txt
if errorlevel 1 goto failed
if not exist ".env" (
  py setup.py
  if errorlevel 1 goto failed
)
echo.
echo Starting Voltix. Keep this window open while the bot is online.
py main.py
echo.
echo Voltix has stopped.
pause
exit /b 0
:failed
echo.
echo Setup failed. Check the message above.
pause
exit /b 1
