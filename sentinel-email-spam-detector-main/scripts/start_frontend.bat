@echo off
setlocal
title SENTINEL Frontend (Vite - Port 5173)

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%..\frontend"

echo ==============================================================================
echo   SENTINEL // React + TypeScript + Vite Dashboard
echo   Port: 5173 -- Host: 127.0.0.1
echo ==============================================================================
echo.

call npm run dev
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Frontend dev server terminated with exit code %ERRORLEVEL%.
    pause
)
