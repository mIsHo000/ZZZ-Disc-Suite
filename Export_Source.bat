@echo off
cd /d "%~dp0"
if exist "Build\venv\Scripts\python.exe" (
  "Build\venv\Scripts\python.exe" "%~dp0export_source.py"
) else (
  py.exe -3 "%~dp0export_source.py"
)
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" echo SOURCE EXPORT FAILED: %RC%
if "%RC%"=="0" explorer "%~dp0SourceExports"
pause
exit /b %RC%
