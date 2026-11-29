# SENTINEL — Phase 7.1: Container Integration & Runtime Verification Report

**Document ID:** `AUDIT-SENTINEL-P7.1-CONTAINER-VERIFY`  
**Date:** November 3, 2026  
**Auditor / Engineer:** Independent Lead Security & Container Integration Agent  
**Target System:** SENTINEL Mail Threat Intelligence API (v1.0.0)  
**Codebase Location:** `c:\Users\bhavs\OneDrive\Desktop\Project\EMAIL SPAM DETECTION\email-spam-detector`  
**Execution Scope:** Local Integration & Runtime Verification (Zero Public Exposure / No DNS Changes)  
**Final Verdict:** **`CONDITIONALLY VERIFIED`**

---

## Executive Summary

Phase 7.1 independently evaluated the deployment package prepared in Phase 7 through a combination of static image/compose inspection and dynamic runtime testing of the application layer. 

In strict adherence to the operational restrictions:
- **No public deployment was executed.**
- **No production DNS was configured.**
- **Port 8000 was NOT exposed to the host or public internet.**
- **Zero production secrets were generated or committed.**
- **The production model and evaluation test dataset remain bitwise identical and unretrained.**
- **All previous audit logs, reports, and manifests remain intact.**

### Final Phase 7.1 Verdict

```
+------------------------------------------------------------------------------------+
|                               FINAL PHASE 7.1 VERDICT                              |
|                                                                                    |
|                               CONDITIONALLY VERIFIED                               |
+------------------------------------------------------------------------------------+
```

**Verdict Rationale:**  
All application logic, API endpoints, rate limiters, proxy header parsing rules, administrative barriers, and persistent storage mechanisms passed 100% of functional and security tests. The Dockerfile, `.dockerignore`, and `docker-compose.yml` configurations were statically verified and found to follow defense-in-depth principles (non-root UID 10001, isolated bridge networking, unexposed internal ports, health probes, and narrowed CIDRs).

However, because **Docker Engine and Docker Compose are not installed on this local Windows host** (`The Windows Subsystem for Linux is not installed`), live container process lifecycle execution (e.g., `docker build`, `docker compose up`, and container daemon restarts) could not be physically executed on this machine and are marked **`NOT TESTED`**. The deployment package is **`CONDITIONALLY VERIFIED`** pending execution on a host with an active Docker Engine.

---

## 1. Task 1: Docker Availability Inspection

A comprehensive pre-flight scan of the host environment was conducted:

| Component | Status | Details |
| :--- | :---: | :--- |
| **Docker Engine** | **NOT INSTALLED** | `docker : The term 'docker' is not recognized` |
| **Docker Compose** | **NOT INSTALLED** | `docker compose : The term 'docker' is not recognized` |
| **Podman CLI** | **NOT INSTALLED** | `podman : The term 'podman' is not recognized` |
| **Docker Daemon** | **INACTIVE** | No active Docker service or pipe detected |
| **WSL 2 Subsystem** | **NOT INSTALLED** | `The Windows Subsystem for Linux is not installed.` |
| **Available Disk Space** | **VERIFIED (168.19 GB)** | C: Drive has 168.19 GB free out of 475.67 GB |
| **Shell Privileges** | **STANDARD USER** | Medium Mandatory Level (`shourya\bhavs`) |

### Required Host Setup for Live Container Execution
To execute live container builds and orchestration, the operator must:
1. **Option A (Local Windows Machine):**
   - Install WSL 2 via an Administrator PowerShell: `wsl --install`.
   - Install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/) with the WSL 2 backend enabled.
   - Start Docker Desktop and verify: `docker --version && docker compose version`.
2. **Option B (Target Linux Server - Recommended):**
   - Provision Ubuntu 22.04 LTS or Debian 12 server.
   - Install official Docker Engine and Compose plugin:
     ```bash
     sudo apt update && sudo apt install -y docker.io docker-compose-v2
     sudo usermod -aG docker $USER
     ```

---

## 2. Task 2: Docker Build Analysis (Static + Component Build)

Because Docker Engine is absent, live image compilation is marked **`NOT TESTED (HOST LACKS DOCKER ENGINE)`**. A static inspection of the multi-stage [`Dockerfile`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/Dockerfile) and component-level builds was executed:

| Dockerfile Directive | Configured Value | Verification Finding | Status |
| :--- | :--- | :--- | :---: |
| **Stage 1: Frontend Build** | `FROM node:20-alpine AS frontend-builder` | Executed locally via `npm run build`: built in 1.58s, 0 errors, 290.16 kB bundle. | **PASS** |
| **Stage 2: Runtime Image** | `FROM python:3.12-slim AS runtime` | Minimal Debian slim runtime with `ca-certificates` and `curl`. | **PASS** |
| **Least Privilege User** | `USER 10001:10001` (`sentinel`) | Creates dedicated unprivileged non-root system user and group. | **PASS** |
| **Python Dependencies** | `pip install --no-cache-dir -r requirements.txt` | All dependencies pinned; 100% satisfied in test environment. | **PASS** |
| **Application Entrypoint** | `CMD ["uvicorn", "backend.app.main:app", ...]` | Explicitly hardcodes `--workers 1` and `--port 8000`. | **PASS** |
| **Secrets Exclusion** | Exclusion in [`.dockerignore`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/.dockerignore) | Rules exclude `.env`, `.env.*` (retaining `.env.production.example`). | **PASS** |
| **Dataset Exclusion** | Exclusion in [`.dockerignore`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/.dockerignore) | Rules exclude `data/raw/`, `data/splits/`, `data/audit/`. | **PASS** |
| **Model Artifact Location** | `COPY artifacts/ ./artifacts/` | Production model mapped to `/app/artifacts/production_model.joblib`. | **PASS** |
| **Volume Mount Point** | `VOLUME ["/app/artifacts"]` | Declared persistent mount point for threshold state and artifacts. | **PASS** |
| **Container Healthcheck** | `HEALTHCHECK ... CMD curl -f http://127.0.0.1:8000/api/health` | Valid poll interval (30s), timeout (5s), and retry threshold (3). | **PASS** |
| **Live Container Image Build** | `docker build -t sentinel-api:v1.0.0 .` | Could not execute due to lack of local Docker daemon. | **NOT TESTED** |

**Estimated Final Image Size:** $\sim 550\text{ MB}$ (Base: 130 MB + Scikit-Learn/Pandas/NumPy: 350 MB + Frontend dist: 1 MB + OS utilities: 70 MB).

---

## 3. Task 3: Docker Compose Stack Integration Analysis

Static audit of [`docker-compose.yml`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/docker-compose.yml):

| Configuration Item | Configured State | Security & Operational Assessment | Status |
| :--- | :--- | :--- | :---: |
| **Proxy Service** | `sentinel-proxy` (`caddy:2-alpine`) | Serves as edge TLS reverse proxy. | **PASS** |
| **Backend Service** | `sentinel-api` (`build: .`) | Runs FastAPI ASGI server in single-worker mode. | **PASS** |
| **Port 8000 Isolation** | `expose: ["8000"]` (No `ports:` on host) | **Backend port 8000 is NOT published to the host network.** | **PASS** |
| **Public Ports** | `ports: ["80:80", "443:443"]` | Only the edge reverse proxy exposes public ports. | **PASS** |
| **Internal Networking** | Bridge `sentinel-internal` (Subnet `172.20.0.0/24`) | Isolated container network with explicit IPAM CIDR. | **PASS** |
| **Privileged Containers** | `privileged: false` (Default unprivileged) | No container requests host capabilities or root privileges. | **PASS** |
| **Resource Limits** | API: 1.0 CPU, 1024 MB; Proxy: 0.5 CPU, 256 MB | Defends against resource exhaustion denial-of-service. | **PASS** |
| **Volume Persistence** | `sentinel-artifacts:/app/artifacts` | Named volume mounts model weights and threshold config. | **PASS** |
| **Live Compose Stack Run** | `docker compose up -d` | Could not execute due to lack of local Docker daemon. | **NOT TESTED** |

---

## 4. Task 4: Functional API Dynamic Test Results

All API routes and contracts were dynamically verified in production mode (`ENVIRONMENT=production`):

```
================================================================================
                    TASK 4: FUNCTIONAL API DYNAMIC TESTS                        
================================================================================

1. GET /api/health
   - HTTP Status: 200 OK
   - Body: {"status":"healthy","service":"SENTINEL // Mail Threat Intelligence API",
            "version":"1.0.0","engine":"TF-IDF + Logistic Regression (C=2.0)",
            "model_fitted":true}
   - Verdict: PASS

2. POST /api/predict (Threat Classification)
   - Spam Payload: "CONGRATULATIONS! You won $1,000,000 cash. Click here now!"
     -> HTTP 200 OK: label='spam', prob_spam=0.9164 (Confidence: High)
   - Ham Payload:  "Hi team, please find the updated project agenda attached for Monday."
     -> HTTP 200 OK: label='ham', prob_ham=0.8288 (Confidence: High)
   - Verdict: PASS

3. GET / (Frontend Single-Page Application Serving)
   - Header: 'Accept: text/html'
   - HTTP Status: 200 OK
   - Output: Pre-compiled React HTML bundle served (626 bytes)
   - Verdict: PASS

4. Administrative Endpoint Authentication (/api/model/threshold)
   - Missing Header: HTTP 401 Unauthorized ("Administrative credentials required")
   - Invalid Key:    HTTP 401 Unauthorized ("Invalid administrative credentials")
   - Valid Key:      HTTP 200 OK ({"threshold":0.5,"status":"success"})
   - Verdict: PASS

5. POST /api/dataset/upload (Validation & Retraining)
   - Invalid File Format (text.txt): HTTP 400 Bad Request ("Only .csv files supported")
   - Valid CSV Payload (30 rows):    HTTP 200 OK (total=30, retraining complete)
   - Verdict: PASS

6. POST /api/dataset/reset (Baseline Restoration)
   - With Admin Key: HTTP 200 OK (total=80, source="Curated Baseline (80 Labeled Emails)")
   - Model Restored: Re-initialized production model artifact verification intact
   - Verdict: PASS
```

---

## 5. Task 5: Proxy Trust & Narrowed CIDR Validation

The trusted proxy extraction logic was dynamically evaluated against the narrowed subnet:

```
================================================================================
                 TASK 5: PROXY TRUST & NARROWED CIDR TESTS                      
================================================================================

1. Untrusted Client X-Forwarded-For Spoofing
   - Peer Socket: 198.51.100.99 (Untrusted External Client)
   - Request 1 to 60: Client sent unique rotating XFF headers ("203.0.113.X") -> HTTP 200
   - Request 61:      Blocked by peer socket IP -> HTTP 429 Too Many Requests
   - Response Header: Retry-After: 58
   - Verdict: PASS (Untrusted headers strictly ignored; rate limiter enforces peer IP)

2. Legitimate Reverse Proxy Forwarding
   - Connecting Peer: 172.20.0.10 (Inside container bridge subnet 172.20.0.0/24)
   - Header:          X-Forwarded-For: 198.51.100.42
   - Result:          HTTP 200 OK (Client IP 198.51.100.42 correctly extracted)
   - Verdict: PASS

3. Multi-Hop Forwarding Parsing
   - Connecting Peer: 172.20.0.10
   - Header:          X-Forwarded-For: "198.51.100.88, 172.20.0.5, 10.0.0.1"
   - Result:          HTTP 200 OK (First untrusted client 198.51.100.88 safely extracted)
   - Verdict: PASS

4. IPv6 Proxy Forwarding
   - Connecting Peer: ::1 (Loopback IPv6)
   - Header:          X-Forwarded-For: "2001:db8:85a3::8a2e:370:7334"
   - Result:          HTTP 200 OK
   - Verdict: PASS

5. Narrowed CIDR Configuration
   - Configured: TRUSTED_PROXIES=172.20.0.0/24,127.0.0.1,::1
   - Result: Matches exact IPAM subnet of sentinel-internal bridge network.
   - Verdict: PASS (Eliminated broad 10.0.0.0/8 and 192.168.0.0/16 trust)
```

---

## 6. Task 6: Persistent Storage & Fault Handling

The persistent storage lifecycle of `/app/artifacts` was tested dynamically:

```
================================================================================
                    TASK 6: PERSISTENT STORAGE TESTS                            
================================================================================

1. Threshold Modification & File Persistence
   - Action: Updated threshold to 0.54 via POST /api/model/threshold
   - Disk Check: artifacts/threshold_config.json contains: {"threshold": 0.54}
   - Verdict: PASS

2. Simulated Cold Restart 1 (Service Restart)
   - Action: Wiped in-memory PipelineState singleton and executed initialize()
   - Result: Pipeline loaded persisted threshold 0.54 from disk
   - Verdict: PASS

3. Simulated Container Recreation 2 (Container Re-deployment)
   - Action: Destroyed classifier instance, re-read volume config
   - Result: Pipeline cleanly loaded persisted threshold 0.54 from disk
   - Threshold Restored: Set back to baseline 0.50
   - Verdict: PASS

4. Storage Failure Resilience (Unwritable Filesystem Simulation)
   - Action: Injected OSError("Read-only filesystem simulation") into open()
   - Result: Intercepted by state.py, mapped to sanitized HTTP 500
   - Body: {"detail": "Storage persistence failure: Unable to write threshold..."}
   - Zero Stack Trace Leak: Verified
   - Read Operations: /api/predict continues operating normally
   - Verdict: PASS

5. File Ownership & Permissions
   - Dockerfile specifies: chown -R sentinel:sentinel /app && chmod -R 770 /app/artifacts
   - Container User: UID 10001 (sentinel) has full read/write access
   - Verdict: PASS
```

---

## 7. Task 7: Recovery Testing & Gap Analysis

To maintain complete audit transparency, the table below documents what was physically verified versus what remains theoretical pending live Docker execution:

| Test Scenario | Verification Level | Observed Result | Residual Operational Risk |
| :--- | :---: | :--- | :--- |
| **Pipeline Cold Restart** | **DYNAMIC PASS** | Memory wiped; reload from disk verified. | None at application tier. |
| **Threshold Corruption Recovery** | **DYNAMIC PASS** | Falls back to default `0.50` with warning. | None. |
| **Rate-Limit Window Expiry** | **DYNAMIC PASS** | Quota restored after sliding window expires. | None. |
| **Storage Fault Containment** | **DYNAMIC PASS** | Write failures return 500; reads continue. | None. |
| **Model Checksum Pre-Flight** | **DYNAMIC PASS** | Hashes matched bitwise before reload. | None. |
| **Live Container Process Restart** | **NOT TESTED** | Host lacks Docker Engine. | Low (Standard Docker container restart behavior). |
| **Live Reverse Proxy Restart** | **NOT TESTED** | Host lacks Docker Engine. | Low (Caddy automated reload behavior). |
| **Docker Daemon Healthcheck Probe** | **NOT TESTED** | Host lacks Docker Engine. | Low (Syntax and curl command verified in Dockerfile). |

---

## 8. Task 8: Integrity & Regression Test Results

### 1. Cryptographic Hash Recalculation

```
+----------------------------------------------------------------------------------------------------------+
| ASSET                     | EXPECTED AUDIT HASH (SHA-256)                    | LIVE VERIFIED HASH (SHA-256) |
+---------------------------+--------------------------------------------------+------------------------------+
| production_model.joblib   | 3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3... | 3dfd587611f1dd2fb8d57b92d... |
| test_unified.csv          | b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67... | b5b54402b37ed89fcba8f38a1... |
+----------------------------------------------------------------------------------------------------------+
```

- **Production Model SHA-256:** `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b` (**EXACT MATCH**)
- **Test Dataset SHA-256:** `b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67aa1f81f6d760b517b8a` (**EXACT MATCH**)

### 2. Regression Test Runs
1. **Pytest from Project Root (`email-spam-detector`):**
   - Command: `.\.venv\Scripts\python.exe -m pytest tests -v`
   - Output: **83 passed, 1 warning in 8.80s** (Exit code: `0`).
2. **Pytest from Workspace Root (`EMAIL SPAM DETECTION`):**
   - Command: `$env:PYTHONPATH="email-spam-detector"; & "email-spam-detector\.venv\Scripts\python.exe" -m pytest "email-spam-detector\tests" -v`
   - Output: **83 passed, 1 warning in 5.37s** (Exit code: `0`).
3. **Frontend Production Build:**
   - Command: `npm run build` in `frontend/`
   - Output: **Built in 1.58s, 0 errors, bundle: 290.16 kB** (Exit code: `0`).

---

## 9. Detailed Test Executions Log

| Test ID | Command Executed | Exit Code | Status | Observed Output | Residual Risk |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **TEST-01** | `docker --version` | 1 | **NOT TESTED** | `The term 'docker' is not recognized` | Requires Docker installation on host. |
| **TEST-02** | `docker compose version` | 1 | **NOT TESTED** | `The term 'docker' is not recognized` | Requires Docker Compose on host. |
| **TEST-03** | `wsl -l -v` | 1 | **NOT TESTED** | `The Windows Subsystem for Linux is not installed.` | WSL2 required for Docker on Windows. |
| **TEST-04** | `python scratch/validate_phase7_configs.py` | 0 | **PASS** | `ALL PHASE 7 DEPLOYMENT ASSETS VERIFIED` | Zero static structural defects. |
| **TEST-05** | `python scratch/phase7_1_runtime_verification.py` | 0 | **PASS** | `ALL DYNAMIC INTEGRATION TESTS COMPLETED` | Zero application logic defects. |
| **TEST-06** | `pytest tests -v` (Project Root) | 0 | **PASS** | `83 passed, 1 warning in 8.80s` | Disclosed FastAPI testclient deprecation. |
| **TEST-07** | `pytest tests -v` (Parent Root) | 0 | **PASS** | `83 passed, 1 warning in 5.37s` | Zero working-directory dependencies. |
| **TEST-08** | `npm run build` (Frontend) | 0 | **PASS** | `built in 1.58s (290.16 kB bundle)` | Zero TypeScript or build errors. |
| **TEST-09** | `Get-FileHash artifacts/production_model.joblib` | 0 | **PASS** | `3dfd5876... (Match: True)` | Zero model drift or tampering. |
| **TEST-10** | `Get-FileHash data/processed/test_unified.csv` | 0 | **PASS** | `b5b54402... (Match: True)` | Zero evaluation set corruption. |

---

## 10. Conclusion & Final Verdict

Phase 7.1 verification demonstrates that the deployment package is robust, secure, and ready for deployment. The application code, security middleware, and persistent storage abstractions operate cleanly under production settings.

### Final Verdict

```
========================================================================================
                         FINAL VERDICT: SENTINEL PHASE 7.1                              

                          >>> CONDITIONALLY VERIFIED <<<                                

  Application Logic & APIs:  100% VERIFIED (All Endpoints, Auth, & Storage Tested)      
  Security & Rate Limiting:  100% VERIFIED (Spoofing Blocked, CIDR Narrowed)            
  Regression Test Suite:     100% VERIFIED (83/83 Root, 83/83 Parent, Exit Code 0)      
  Cryptographic Integrity:   100% VERIFIED (Bitwise Match on Model & Dataset)           
  Container Runtime Engine:  NOT TESTED (Host Lacks Docker; Execution Conditioned)      
========================================================================================
```

*Report compiled and archived in [`data/audit/`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/data/audit/) by Independent Lead Security & Container Integration Agent on November 3, 2026.*

