@echo off
setlocal

REM ==============================================================================
REM   SENTINEL // Email Threat Intelligence - One-Command Background Launcher
REM ==============================================================================

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

title SENTINEL System Launcher

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%\scripts\start_services.ps1"
set "EXIT_CODE=%ERRORLEVEL%"

if %EXIT_CODE% neq 0 (
    echo.
    echo ==============================================================================
    echo [ERROR] Startup failed with exit code %EXIT_CODE%.
    echo Please inspect the runtime logs for troubleshooting:
    echo   Backend Log : %SCRIPT_DIR%\logs\backend.log
    echo   Frontend Log: %SCRIPT_DIR%\logs\frontend.log
    echo ==============================================================================
    echo.
    pause
    exit /b %EXIT_CODE%
)

REM Exit immediately upon success so all launcher/cmd windows close automatically
exit /b 0
