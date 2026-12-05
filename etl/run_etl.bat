@echo off
REM Dipakai Windows Task Scheduler. Menjalankan ETL dan menulis log ke folder logs.
cd /d "%~dp0"
python etl.py
exit /b %ERRORLEVEL%
