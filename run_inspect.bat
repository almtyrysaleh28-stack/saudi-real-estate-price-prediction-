@echo off
cd /d "%~dp0"
python inspect_db.py
echo.
echo Finished. Send db_report.txt to Claude.
pause
