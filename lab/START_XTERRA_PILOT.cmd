@echo off
setlocal
cd /d "%~dp0"
python -B "%~dp0field_recorder.py"
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
