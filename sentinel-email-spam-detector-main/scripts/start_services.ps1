<#
.SYNOPSIS
    SENTINEL Mail Threat Intelligence - Service Launcher
.DESCRIPTION
    Launches SENTINEL in Production Mode (serving compiled static frontend directly
    from FastAPI at port 8000) or Development Mode (running Vite dev server alongside FastAPI).
#>

[CmdletBinding()]
param(
    [switch]$Development
)

$ErrorActionPreference = "Stop"

$rootDir = Split-Path -Parent $PSScriptRoot
$logsDir = Join-Path $rootDir "logs"
$pythonExe = Join-Path $rootDir ".venv\Scripts\python.exe"
$backendEntry = Join-Path $rootDir "backend\app\main.py"
$frontendDir = Join-Path $rootDir "frontend"
$frontendPkg = Join-Path $frontendDir "package.json"
$frontendDist = Join-Path $frontendDir "dist"
$frontendIndex = Join-Path $frontendDist "index.html"

$backendLog = Join-Path $logsDir "backend.log"
$frontendLog = Join-Path $logsDir "frontend.log"
$backendPidFile = Join-Path $logsDir "backend.pid"
$frontendPidFile = Join-Path $logsDir "frontend.pid"

Write-Host ""
Write-Host "==============================================================================" -ForegroundColor Cyan
if ($Development) {
    Write-Host "  SENTINEL // Mail Threat Intelligence - Launcher [DEVELOPMENT MODE]" -ForegroundColor Cyan
} else {
    Write-Host "  SENTINEL // Mail Threat Intelligence - Launcher [HARDENED PRODUCTION MODE]" -ForegroundColor Green
}
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

# -----------------------------------------------------------------------------
# Step 1: Pre-flight Verification
# -----------------------------------------------------------------------------
Write-Host "[1/4] Verifying project environment and dependencies..." -ForegroundColor Yellow

if (-not (Test-Path $pythonExe)) {
    Write-Host "[ERROR] Python virtual environment was not found at $pythonExe" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $backendEntry)) {
    Write-Host "[ERROR] Backend application entrypoint was not found at $backendEntry" -ForegroundColor Red
    exit 1
}

# Ensure logs directory exists
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
}

Write-Host "  - Python interpreter: OK" -ForegroundColor Green
Write-Host "  - Backend entrypoint: OK" -ForegroundColor Green
Write-Host "  - Logs directory:     OK" -ForegroundColor Green

# -----------------------------------------------------------------------------
# Step 2: Production Bundle Verification / Build
# -----------------------------------------------------------------------------
if (-not $Development) {
    Write-Host ""
    Write-Host "[2/4] Verifying compiled production frontend assets..." -ForegroundColor Yellow
    if (-not (Test-Path $frontendIndex)) {
        Write-Host "  - Production bundle not found. Building via npm run build..." -ForegroundColor Yellow
        Push-Location $frontendDir
        try {
            $buildProc = Start-Process -FilePath "cmd.exe" -ArgumentList "/c npm run build" -Wait -NoNewWindow -PassThru
            if ($buildProc.ExitCode -ne 0) {
                Write-Host "[ERROR] Frontend compilation failed with code $($buildProc.ExitCode)." -ForegroundColor Red
                Pop-Location
                exit 1
            }
        } finally {
            Pop-Location
        }
        Write-Host "  - Frontend production build compiled successfully." -ForegroundColor Green
    } else {
        Write-Host "  - Production bundle verified (dist/index.html present)." -ForegroundColor Green
    }
} else {
    Write-Host ""
    Write-Host "[2/4] Verifying development environment..." -ForegroundColor Yellow
    Write-Host "  - Development hot-reloading mode selected." -ForegroundColor Cyan
}

# -----------------------------------------------------------------------------
# Step 3: Initialize Backend Service
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "[3/4] Initializing FastAPI Backend service..." -ForegroundColor Yellow

$backendAlreadyRunning = $false
try {
    $healthCheck = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -Method Get -TimeoutSec 2 -ErrorAction Stop
    if ($healthCheck.status -eq "healthy") {
        $backendAlreadyRunning = $true
    }
} catch {
    $backendAlreadyRunning = $false
}

if ($backendAlreadyRunning) {
    Write-Host "  [INFO] FastAPI Backend is already running and healthy on port 8000." -ForegroundColor Cyan
} else {
    $port8000Check = netstat -ano | Select-String ":8000\s+.*LISTENING"
    if ($port8000Check) {
        Write-Host "[ERROR] Port 8000 is occupied by an unrecognized process: $port8000Check" -ForegroundColor Red
        exit 1
    }

    Write-Host "  - Launching FastAPI Backend on port 8000 in background..." -ForegroundColor Gray
    "=== SENTINEL Backend Log Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -FilePath $backendLog -Encoding utf8

    $backendCmd = "cmd.exe /c `"`"$pythonExe`" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1 --proxy-headers >> `"$backendLog`" 2>&1`""
    
    $procClass = [wmiclass]"Win32_Process"
    $procStartup = [wmiclass]"Win32_ProcessStartup"
    $startup = $procStartup.CreateInstance()
    $startup.ShowWindow = 0
    $backendRes = $procClass.Create($backendCmd, $rootDir, $startup)

    if ($backendRes.ReturnValue -ne 0) {
        Write-Host "[ERROR] Failed to start backend service (Code: $($backendRes.ReturnValue))" -ForegroundColor Red
        exit 1
    }

    Set-Content -Path $backendPidFile -Value $backendRes.ProcessId
    Write-Host "  - Backend started in background (PID: $($backendRes.ProcessId))." -ForegroundColor Green
}

# -----------------------------------------------------------------------------
# Step 4: Frontend Service Routing
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "[4/4] Configuring frontend presentation layer..." -ForegroundColor Yellow

$activeFrontendUrl = "http://127.0.0.1:8000"

if ($Development) {
    Write-Host "  - Launching Vite Development Server..." -ForegroundColor Gray
    "=== SENTINEL Frontend Dev Log Started $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss') ===" | Out-File -FilePath $frontendLog -Encoding utf8

    $frontendCmd = "cmd.exe /c `"npm run dev >> `"$frontendLog`" 2>&1`""
    $procClass = [wmiclass]"Win32_Process"
    $procStartup = [wmiclass]"Win32_ProcessStartup"
    $startup = $procStartup.CreateInstance()
    $startup.ShowWindow = 0
    $frontendRes = $procClass.Create($frontendCmd, $frontendDir, $startup)

    if ($frontendRes.ReturnValue -ne 0) {
        Write-Host "[ERROR] Failed to start frontend dev server." -ForegroundColor Red
        exit 1
    }

    Set-Content -Path $frontendPidFile -Value $frontendRes.ProcessId
    $activeFrontendUrl = "http://localhost:5173"
    Write-Host "  - Vite Dev Server started (PID: $($frontendRes.ProcessId))." -ForegroundColor Green
} else {
    Write-Host "  - Serving compiled static frontend directly via FastAPI ASGI (port 8000)." -ForegroundColor Green
    Write-Host "  - Zero dev server memory overhead or open dev ports." -ForegroundColor Gray
}

# -----------------------------------------------------------------------------
# Step 5: Service Readiness Check
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "Waiting for services to become ready..." -ForegroundColor Yellow

$backendReady = $false
$timeoutSeconds = 30
$startTime = [Environment]::TickCount

while (([Environment]::TickCount - $startTime) -lt ($timeoutSeconds * 1000)) {
    try {
        $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -Method Get -TimeoutSec 1 -ErrorAction SilentlyContinue
        if ($health.status -eq "healthy") {
            $backendReady = $true
            break
        }
    } catch {}
    Start-Sleep -Milliseconds 500
}

if (-not $backendReady) {
    Write-Host "[ERROR] Backend service failed to become healthy within $timeoutSeconds seconds." -ForegroundColor Red
    if (Test-Path $backendLog) {
        Get-Content $backendLog -Tail 15 | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
    }
    exit 1
}

Write-Host "  - Service health check: READY (http://127.0.0.1:8000/api/health)" -ForegroundColor Green

# -----------------------------------------------------------------------------
# Step 6: Success Banner and Launch
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host "  SENTINEL System Online" -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host "  Dashboard URL      : $activeFrontendUrl" -ForegroundColor White
Write-Host "  Health Endpoint    : http://127.0.0.1:8000/api/health" -ForegroundColor White
Write-Host "  Mode               : $(if ($Development) {'Development (Vite Dev Server)'} else {'Production (FastAPI Static Serving)'})" -ForegroundColor White
Write-Host ""
Write-Host "  Backend Log File   : $backendLog" -ForegroundColor Gray
Write-Host "  To stop services cleanly, run: stop.bat" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host ""

Write-Host "Opening web browser to $activeFrontendUrl..." -ForegroundColor Yellow
Start-Process $activeFrontendUrl
Start-Sleep -Milliseconds 500

exit 0
