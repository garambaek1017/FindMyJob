@echo off
setlocal EnableExtensions
title Job Radar Data Reset

set "ROOT=%~dp0"
set "DB=%ROOT%data\jobs.db"
set "DB_WAL=%ROOT%data\jobs.db-wal"
set "DB_SHM=%ROOT%data\jobs.db-shm"

echo.
echo ========================================
echo   Personal Job Radar Data Reset
echo ========================================
echo.
echo This will permanently delete all collected jobs,
echo favorites, and application statuses from:
echo %DB%
echo.
echo Close the Job Radar API and Web server windows first.
echo.

choice /C YN /N /M "Reset all Job Radar data? (Y/N): "
if errorlevel 2 (
    echo.
    echo Reset canceled. No files were changed.
    timeout /t 2 /nobreak >nul
    exit /b 0
)

if exist "%DB_WAL%" (
    del /F /Q "%DB_WAL%"
    if errorlevel 1 goto :delete_error
)

if exist "%DB_SHM%" (
    del /F /Q "%DB_SHM%"
    if errorlevel 1 goto :delete_error
)

if exist "%DB%" (
    del /F /Q "%DB%"
    if errorlevel 1 goto :delete_error
)

echo.
echo Data reset complete.
echo Run start-job-radar.bat to create a new empty database.
echo.
pause
exit /b 0

:delete_error
echo.
echo [ERROR] The database could not be deleted.
echo Close the Job Radar API and Web server windows, then try again.
echo.
pause
exit /b 1
