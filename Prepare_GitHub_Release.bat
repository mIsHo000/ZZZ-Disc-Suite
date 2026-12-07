@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Prepare_GitHub_Release.ps1"
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo PREPARATION FAILED: %RC%
pause
exit /b %RC%
