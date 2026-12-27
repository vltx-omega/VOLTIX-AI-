@echo off
setlocal
title Voltix Bot
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONNOUSERSITE=1"

echo ========================================
echo              VOLTIX BOT
echo       PORTABLE - NO WINDOWS INSTALL
echo ========================================
echo.

set "PYTHON=%~dp0portable-python\python.exe"
if not exist "%PYTHON%" (
  echo ERROR: Voltix portable runtime is missing.
  echo Download the "voltix-portable-windows" artifact from the
  echo latest successful "Build portable Windows bot" workflow:
  echo https://github.com/vltx-omega/VOLTIX-AI-/actions
  echo Extract the artifact, then run START_VOLTIX.bat from its folder.
  pause
  exit /b 1
)

echo [1/2] Checking private configuration...
if not exist ".env" (
  echo First launch: setup will ask for your bot credentials.
  echo They are saved only in this Voltix folder.
  "%PYTHON%" setup.py
  if errorlevel 1 goto failed
)

"%PYTHON%" -c "from dotenv import load_dotenv; import os; load_dotenv(); raise SystemExit(0 if os.getenv('DISCORD_TOKEN','').strip() else 2)"
if errorlevel 1 (
  echo ERROR: DISCORD_TOKEN is missing from the private .env file.
  echo Run setup.py again after an adult account owner has the bot token.
  pause
  exit /b 1
)

echo [2/2] Starting Voltix...
echo No system Python or Windows PATH changes are required.
echo Keep this window open. Closing it stops the bot.
echo Press Ctrl+C to stop Voltix.
echo.
"%PYTHON%" main.py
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
