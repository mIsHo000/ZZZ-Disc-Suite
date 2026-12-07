@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Collect_Release_Evidence.ps1" -BuilderDir "%CD%"
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
