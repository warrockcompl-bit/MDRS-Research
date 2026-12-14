@echo off
setlocal
cd /d "%~dp0"
python -B "%~dp0field_recorder.py" --plan "%~dp0field_plan_quick_v205.json" --session "%~dp0pilot-quick-v205.sqlite3" --seed 205
set "RESULT=%ERRORLEVEL%"
pause
exit /b %RESULT%
