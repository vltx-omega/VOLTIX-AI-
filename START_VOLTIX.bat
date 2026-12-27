@echo off
setlocal
title Voltix Bot
cd /d "%~dp0"
set "PYTHONUTF8=1"

echo ========================================
echo              VOLTIX BOT
echo ========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python 3.10 or newer was not found.
  echo Install Python from https://www.python.org/downloads/
  echo Select "Add Python to PATH" during installation.
  pause
  exit /b 1
)

echo [1/4] Preparing Voltix's private Python environment...
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)

echo [2/4] Installing/updating bot packages...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 goto failed

echo [3/4] Checking private configuration...
if not exist ".env" (
  echo First launch: the private setup will ask for the bot credentials.
  echo The input is hidden and saved only in this folder's ignored .env file.
  ".venv\Scripts\python.exe" setup.py
  if errorlevel 1 goto failed
)

".venv\Scripts\python.exe" -c "from dotenv import load_dotenv; import os; load_dotenv(); raise SystemExit(0 if os.getenv('DISCORD_TOKEN','').strip() else 2)"
if errorlevel 1 (
  echo ERROR: DISCORD_TOKEN is missing from the private .env file.
  echo Run setup again after an adult account owner has the bot token.
  pause
  exit /b 1
)

echo [4/4] Starting Voltix...
echo Keep this window open. Closing it stops the bot.
echo Press Ctrl+C to stop Voltix.
echo.
".venv\Scripts\python.exe" main.py
set "BOT_EXIT=%ERRORLEVEL%"
echo.
if not "%BOT_EXIT%"=="0" (
  echo Voltix stopped with exit code %BOT_EXIT%.
  echo Read the error above, fix the cause, then double-click this file again.
) else (
  echo Voltix has stopped.
)
pause
exit /b %BOT_EXIT%

:failed
echo.
echo SETUP FAILED. Read the error above.
pause
exit /b 1
