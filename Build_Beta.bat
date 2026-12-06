@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Build_Beta.ps1" %*
set "RC=%ERRORLEVEL%"
echo.
if not "%RC%"=="0" echo BUILD FAILED: %RC%
pause
exit /b %RC%
