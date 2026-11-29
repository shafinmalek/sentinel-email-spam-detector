@echo off
setlocal

REM ==============================================================================
REM   SENTINEL // Email Threat Intelligence - Service Shutdown Utility
REM ==============================================================================

set "SCRIPT_DIR=%~dp0"
if "%SCRIPT_DIR:~-1%"=="\" set "SCRIPT_DIR=%SCRIPT_DIR:~0,-1%"

title SENTINEL System Shutdown

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_DIR%\scripts\stop_services.ps1"
set "EXIT_CODE=%ERRORLEVEL%"

REM If shutdown was double-clicked in Windows Explorer, show brief confirmation and close
echo %cmdcmdline% | findstr /i "%~f0" >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo.
    echo Window will close automatically in 3 seconds, or press any key...
    timeout /t 3 >nul 2>&1
)

exit /b %EXIT_CODE%
