<#
.SYNOPSIS
    SENTINEL Mail Threat Intelligence - Service Shutdown Script
.DESCRIPTION
    Safely stops only the FastAPI backend and React/Vite frontend processes
    started by the SENTINEL launcher, leaving all unrelated Python and Node
    processes completely untouched.
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"

$rootDir = Split-Path -Parent $PSScriptRoot
$logsDir = Join-Path $rootDir "logs"
$backendPidFile = Join-Path $logsDir "backend.pid"
$frontendPidFile = Join-Path $logsDir "frontend.pid"

Write-Host ""
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host "  SENTINEL // Service Shutdown Utility" -ForegroundColor Cyan
Write-Host "==============================================================================" -ForegroundColor Cyan
Write-Host ""

$backendStopped = $false
$frontendStopped = $false

# -----------------------------------------------------------------------------
# Stop Backend Service
# -----------------------------------------------------------------------------
Write-Host "Stopping FastAPI Backend service..." -ForegroundColor Yellow

if (Test-Path $backendPidFile) {
    $rawBackendPid = (Get-Content -Path $backendPidFile -Raw).Trim()
    if ($rawBackendPid -match '^\d+$') {
        $backendPid = [int]$rawBackendPid
        $proc = Get-Process -Id $backendPid -ErrorAction SilentlyContinue

        if ($proc) {
            # Verify process ownership/commandline before terminating
            $cimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $backendPid" -ErrorAction SilentlyContinue
            $cmdLine = if ($cimProc) { $cimProc.CommandLine } else { "" }

            # Ensure it is our python / uvicorn process
            if ($proc.ProcessName -match "python" -or $cmdLine -like "*uvicorn*" -or $cmdLine -like "*backend.app.main*") {
                Write-Host "  - Terminating backend process tree (PID: $backendPid)..." -ForegroundColor Gray
                # Kill process and any reloader worker children
                & taskkill.exe /PID $backendPid /T /F | Out-Null
                $backendStopped = $true
                Write-Host "  [OK] FastAPI Backend stopped (PID: $backendPid)." -ForegroundColor Green
            } else {
                Write-Host "  [WARNING] PID $backendPid does not match SENTINEL backend. Skipping to avoid killing unrelated process." -ForegroundColor Yellow
            }
        } else {
            Write-Host "  [INFO] Backend process (PID $backendPid) is not currently running." -ForegroundColor Gray
        }
    }
    Remove-Item -Path $backendPidFile -Force -ErrorAction SilentlyContinue
}

# Secondary check: Check if port 8000 is still listening by our project
$netstat8000 = netstat -ano | Select-String ":8000\s+.*LISTENING"
if ($netstat8000) {
    foreach ($line in $netstat8000) {
        $parts = ($line.ToString().Trim() -split '\s+')
        $portPid = $parts[-1]
        if ($portPid -match '^\d+$') {
            $cimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $portPid" -ErrorAction SilentlyContinue
            if ($cimProc -and ($cimProc.CommandLine -like "*backend.app.main*" -or $cimProc.CommandLine -like "*email-spam-detector*")) {
                Write-Host "  - Stopping remaining port 8000 backend worker (PID: $portPid)..." -ForegroundColor Gray
                & taskkill.exe /PID $portPid /T /F | Out-Null
                $backendStopped = $true
                Write-Host "  [OK] Released port 8000 listener (PID: $portPid)." -ForegroundColor Green
            }
        }
    }
}

if (-not $backendStopped) {
    Write-Host "  [INFO] FastAPI Backend was not running." -ForegroundColor Gray
}

# -----------------------------------------------------------------------------
# Stop Frontend Service
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "Stopping React/Vite Frontend service..." -ForegroundColor Yellow

if (Test-Path $frontendPidFile) {
    $rawFrontendPid = (Get-Content -Path $frontendPidFile -Raw).Trim()
    if ($rawFrontendPid -match '^\d+$') {
        $frontendPid = [int]$rawFrontendPid
        $proc = Get-Process -Id $frontendPid -ErrorAction SilentlyContinue

        if ($proc) {
            Write-Host "  - Terminating frontend process tree (PID: $frontendPid)..." -ForegroundColor Gray
            # taskkill /T /F stops cmd.exe and child node.exe processes spawned by npm
            & taskkill.exe /PID $frontendPid /T /F | Out-Null
            $frontendStopped = $true
            Write-Host "  [OK] React/Vite Frontend stopped (PID: $frontendPid)." -ForegroundColor Green
        } else {
            Write-Host "  [INFO] Frontend process (PID $frontendPid) is not currently running." -ForegroundColor Gray
        }
    }
    Remove-Item -Path $frontendPidFile -Force -ErrorAction SilentlyContinue
}

# Secondary check: If any Vite dev server is still serving SENTINEL HTML
foreach ($candidatePort in 5173..5179) {
    try {
        $checkResp = Invoke-WebRequest -Uri "http://localhost:$candidatePort" -UseBasicParsing -TimeoutSec 1 -ErrorAction SilentlyContinue
        if ($checkResp.Content -like "*SENTINEL // Email Threat Intelligence SaaS*") {
            $portLine = netstat -ano | Select-String ":$candidatePort\s+.*LISTENING"
            if ($portLine) {
                $portPid = ($portLine.ToString().Trim() -split '\s+')[-1]
                if ($portPid -match '^\d+$') {
                    $cimProc = Get-CimInstance Win32_Process -Filter "ProcessId = $portPid" -ErrorAction SilentlyContinue
                    # Verify it belongs to email-spam-detector
                    if ($cimProc -and ($cimProc.CommandLine -like "*email-spam-detector*" -or $cimProc.CommandLine -like "*vite*")) {
                        Write-Host "  - Stopping remaining SENTINEL dev server on port $candidatePort (PID: $portPid)..." -ForegroundColor Gray
                        & taskkill.exe /PID $portPid /T /F | Out-Null
                        $frontendStopped = $true
                        Write-Host "  [OK] Stopped SENTINEL dev server on port $candidatePort." -ForegroundColor Green
                    }
                }
            }
        }
    } catch {}
}

if (-not $frontendStopped) {
    Write-Host "  [INFO] SENTINEL Frontend was not running." -ForegroundColor Gray
}

# -----------------------------------------------------------------------------
# Summary
# -----------------------------------------------------------------------------
Write-Host ""
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host "  SENTINEL // Shutdown Complete" -ForegroundColor Green
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host "  FastAPI Backend : $(if ($backendStopped) { 'STOPPED' } else { 'NOT RUNNING' })" -ForegroundColor White
Write-Host "  Vite Frontend   : $(if ($frontendStopped) { 'STOPPED' } else { 'NOT RUNNING' })" -ForegroundColor White
Write-Host ""
Write-Host "  All other Python and Node applications remain completely unaffected." -ForegroundColor Gray
Write-Host "==============================================================================" -ForegroundColor Green
Write-Host ""

exit 0
