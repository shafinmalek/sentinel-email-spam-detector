@echo off
setlocal
title SENTINEL Backend (FastAPI - Port 8000)

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%.."

echo ==============================================================================
echo   SENTINEL // FastAPI Threat Intelligence Service
echo   Port: 8000 -- Host: 127.0.0.1
echo ==============================================================================
echo.

".venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Backend terminated with exit code %ERRORLEVEL%.
    pause
)
