@echo off
setlocal
cd /d "%~dp0"
python -B "%~dp0range_sessions.py"
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
