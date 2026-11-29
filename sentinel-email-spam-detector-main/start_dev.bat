@echo off
setlocal

REM ==============================================================================
REM   SENTINEL // Email Threat Intelligence - Development Mode Launcher
REM ==============================================================================

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

title SENTINEL Dev Launcher

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%\scripts\start_services.ps1" -Development
set "EXIT_CODE=%ERRORLEVEL%"

if %EXIT_CODE% neq 0 (
    echo.
    echo ==============================================================================
    echo [ERROR] Development startup failed with exit code %EXIT_CODE%.
    echo ==============================================================================
    echo.
    pause
    exit /b %EXIT_CODE%
)

exit /b 0
