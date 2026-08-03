@echo off
setlocal EnableExtensions
title Job Radar Launcher

set "ROOT=%~dp0"
set "BACKEND=%ROOT%backend"
set "FRONTEND=%ROOT%frontend"
set "VENV_PYTHON=%BACKEND%\.venv\Scripts\python.exe"

echo.
echo ========================================
echo   Personal Job Radar Launcher
echo ========================================
echo.

rem Add the default Node.js installation directory when PATH is stale.
where node >nul 2>&1
if errorlevel 1 (
    if exist "C:\Program Files\nodejs\node.exe" (
        set "PATH=C:\Program Files\nodejs;%PATH%"
    )
)

where node >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js was not found.
    echo Install Node.js LTS and run this file again:
    echo https://nodejs.org/
    echo.
    pause
    exit /b 1
)

rem Create the Python environment only on the first run.
if not exist "%VENV_PYTHON%" (
    echo [1/4] Creating the Python environment...
    where python >nul 2>&1
    if not errorlevel 1 (
        python -m venv "%BACKEND%\.venv"
    ) else (
        where py >nul 2>&1
        if errorlevel 1 (
            echo [ERROR] Python was not found.
            echo Install Python 3 and run this file again:
            echo https://www.python.org/downloads/
            pause
            exit /b 1
        )
        py -3 -m venv "%BACKEND%\.venv"
    )
    if errorlevel 1 goto :setup_error
) else (
    echo [1/4] Python environment is ready.
)

"%VENV_PYTHON%" -c "import fastapi, requests, bs4, uvicorn" >nul 2>&1
if errorlevel 1 (
    echo [2/4] Installing Python packages...
    "%VENV_PYTHON%" -m pip install -r "%BACKEND%\requirements.txt"
    if errorlevel 1 goto :setup_error
) else (
    echo [2/4] Python packages are ready.
)

rem Install Next.js packages only on the first run.
if not exist "%FRONTEND%\node_modules\next\package.json" (
    echo [3/4] Installing web packages...
    pushd "%FRONTEND%"
    call npm install
    if errorlevel 1 (
        popd
        goto :setup_error
    )
    popd
) else (
    echo [3/4] Web packages are ready.
)

if /I "%~1"=="--check" (
    echo [CHECK OK] Node.js, Python, and project packages are ready.
    exit /b 0
)

echo [4/4] Starting the servers...

call :port_open 8000
if errorlevel 1 (
    start "Job Radar API" /D "%BACKEND%" cmd /k ""%VENV_PYTHON%" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000"
) else (
    echo       API server is already running.
)

call :port_open 3000
if errorlevel 1 (
    start "Job Radar Web" /D "%FRONTEND%" cmd /k "npm run dev"
) else (
    echo       Web server is already running.
)

echo.
echo Waiting for the web server, then opening your browser...
timeout /t 5 /nobreak >nul
start "" "http://localhost:3000"

echo.
echo Done. Keep the two server windows open while using Job Radar.
timeout /t 3 /nobreak >nul
exit /b 0

:port_open
powershell -NoProfile -Command "$c = New-Object Net.Sockets.TcpClient; try { $c.Connect('127.0.0.1', %1); exit 0 } catch { exit 1 } finally { $c.Dispose() }" >nul 2>&1
exit /b %errorlevel%

:setup_error
echo.
echo [ERROR] Setup failed. Review the error above and run this file again.
echo.
pause
exit /b 1
