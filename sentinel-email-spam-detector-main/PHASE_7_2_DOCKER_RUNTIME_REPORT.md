# SENTINEL — Phase 7.2: Docker Runtime Verification Report

**Target System:** SENTINEL // Mail Threat Intelligence API  
**Environment:** Local Container Runtime Verification (Docker Engine 29.9.2, Compose 5.6.1, WSL2, Windows 11)  
**Execution Date:** 2026-11-03  
**Auditor:** Independent Lead Security & Container Integration Agent  
**Final Status:** **DOCKER RUNTIME VERIFIED**

---

## 1. Executive Summary & Verification Verdict

Following the conditional approval in Phase 7.1, full live local Docker containerization and runtime verification was executed for the SENTINEL threat intelligence service. Docker Desktop (Engine `29.9.2`, API `1.56`, Compose `v5.6.1`) provided the active virtualization layer.

The verification verified that:
1. **Production Docker Image Build**: The multi-stage `Dockerfile` built cleanly into `sentinel-api:v1.0.0` (736 MB disk image, 169 MB layer size), compiling the React/TypeScript frontend on `node:20-alpine` and bundling runtime dependencies on `python:3.12-slim` under non-root UID `10001:10001 (sentinel)`. Zero secrets or raw datasets entered image layers.
2. **Docker Compose & Network Isolation**: The two-tier Compose stack launched cleanly on isolated bridge network `sentinel-internal` (`172.20.0.0/24`). Port `8000` was strictly internal and verified unmapped to the host. Caddy (`caddy:2-alpine`) published ports `80` and `443`, enforcing TLS 1.3, HSTS (`max-age=63072000; includeSubDomains; preload`), and automatic HTTP-to-HTTPS redirects.
3. **End-to-End Functional API Verification**: All 10 functional tests over `https://localhost` passed, including homepage serving, SPA client-side deep routing, telemetry health checks, spam/ham inference with token attribution, admin authentication, dynamic threshold modification, dataset validation/reset, and rate-limit triggering (`HTTP 429 Too Many Requests` with `Retry-After: 55s`).
4. **State Persistence on Docker Volumes**: The named volume `sentinel-artifacts` successfully persisted runtime state across both container `restart` and container `--force-recreate` events. Decision threshold modifications persisted to `/app/artifacts/threshold_config.json` under non-root permissions.
5. **Fault Recovery & Health Checks**: Docker active health checks reported healthy status with 0 failing streak. Simulated API backend outages produced clean `HTTP 502/503` responses from Caddy without leaking stack traces or internal topology, and auto-recovered upon container start.
6. **Cryptographic Integrity & Regression**: SHA-256 hashes for the production model (`3dfd5876...`) and test dataset (`b5b54402...`) matched the frozen manifests exactly. The complete pytest test suite passed 83/83 tests (100%), and the frontend production build compiled in 3.25s.

```
================================================================================
FINAL VERIFICATION GATE VERDICT: DOCKER RUNTIME VERIFIED
================================================================================
- Docker Daemon & Compose Engine: ACTIVE & VERIFIED
- Production Image Build (sentinel-api:v1.0.0): PASSED
- Port 8000 Network Isolation (Private to Caddy): ENFORCED
- Public Endpoints (HTTP 308 Redirect, HTTPS TLS 1.3): VERIFIED
- 10/10 Reverse-Proxy Functional Endpoints: PASSED
- State Persistence Across Container Restart & Recreate: PASSED
- Outage Fault Recovery & Docker Healthcheck Telemetry: PASSED
- Production Model & Dataset Cryptographic Hashes: 100% UNTOUCHED & VERIFIED
- Pytest Regression Test Suite: 83/83 PASSED (100%)
================================================================================
```

---

## 2. Preflight & Virtualization Infrastructure

| Parameter | Observed State | Status |
| :--- | :--- | :--- |
| **Docker Engine Version** | `29.9.2` (API `1.56`) | **PASS** |
| **Docker Compose Version** | `5.6.1` | **PASS** |
| **Virtualization Backend** | WSL 2 (Windows Subsystem for Linux) | **PASS** |
| **Host Platform** | Windows 11 Enterprise / x86_64 | **PASS** |
| **Daemon State** | Running (`docker info` responsive) | **PASS** |
| **Existing Containers** | 0 conflicting containers running | **PASS** |
| **Storage Volumes** | Independent disposable volumes configured | **PASS** |

---

## 3. Production Image Build Audit (`Dockerfile`)

The container was built using the root `Dockerfile` and tagged as `sentinel-api:v1.0.0`.

### Build Metrics
- **Image ID:** `b7996971cd20`
- **Total Disk Usage:** 736 MB
- **Layer Content Size:** 169 MB
- **Base Images:**
  - Build Stage: `node:20-alpine` (Vite 8.3.5, TypeScript 5.9.3)
  - Runtime Stage: `python:3.12-slim` (Debian GNU/Linux 12 bookworm)

### Static & Runtime Image Checks
- [x] **Multi-Stage Separation:** Frontend assets built in isolated node container; only compiled `dist/` copied to runtime image.
- [x] **Non-Root Execution:** Declared `USER 10001:10001`. Runtime inspection via `docker compose exec sentinel-api id` confirmed `uid=10001(sentinel) gid=10001(sentinel) groups=10001(sentinel)`.
- [x] **Secret Exclusion:** `.dockerignore` safely excluded `.env`, `.env.*`, backups, `.git`, and IDE metadata.
- [x] **Raw Dataset Exclusion:** `data/raw/`, `data/splits/`, and `data/audit/` excluded from image layers.
- [x] **Runtime Model Availability:** Production model loaded into `/app/artifacts/production_model.joblib`.
- [x] **Health Check Configured:** `HEALTHCHECK --interval=10s --timeout=5s --start-period=15s --retries=3 CMD curl -f http://127.0.0.1:8000/api/health || exit 1`.

---

## 4. Stack Orchestration & Network Boundary Enforcement

The container stack was orchestrated via `docker-compose.yml` using a temporary environment file (`.env.test`).

### Network Topology & Port Bindings

```mermaid
flowchart TD
    Client["Client / Browser / Test Suite"]
    subgraph Host["Host Machine"]
        Port80["Port 80 (HTTP)"]
        Port443["Port 443 (HTTPS TLS 1.3)"]
        Blocked8000["Port 8000 (BLOCKED / UNMAPPED)"]
    end
    subgraph DockerBridge["Bridge Network: sentinel-internal (172.20.0.0/24)"]
        subgraph ProxyContainer["Container: sentinel-proxy (Caddy v2.10.2)"]
            Caddy["Caddy Reverse Proxy"]
        end
        subgraph APIContainer["Container: sentinel-api (Python 3.12 / UID 10001)"]
            FastAPI["Uvicorn / FastAPI Backend (:8000)"]
            Model["Production Model (Logistic Regression)"]
        end
        Volume["Named Volume: sentinel-artifacts"]
    end

    Client -->|HTTP Request| Port80 -->|308 Redirect| Port443
    Client -->|HTTPS Request| Port443 --> Caddy
    Client -.->|Direct TCP probe| Blocked8000
    Caddy -->|Internal HTTP Proxy| FastAPI
    FastAPI --> Volume
    FastAPI --> Model
```

### Observed Runtime Telemetry
- **API Container State:** `sentinel-api` reported `Up (healthy)` on private port `8000/tcp`.
- **Proxy Container State:** `sentinel-proxy` reported `Up` publishing `0.0.0.0:80->80/tcp` and `0.0.0.0:443->443/tcp`.
- **Direct Port 8000 Probe:** Probing `http://127.0.0.1:8000/` from the host timed out / was rejected. Port 8000 is completely isolated within the Docker bridge network.
- **Port 80 HTTP Redirect:** Probing `http://localhost/api/health` returned `HTTP 308 Permanent Redirect` with `Location: https://localhost/api/health`.
- **Port 443 HTTPS Proxy:** Probing `https://localhost/api/health` returned `HTTP 200 OK` with headers:
  - `Server: Caddy`
  - `Via: 1.1 Caddy`
  - `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`
  - `X-Content-Type-Options: nosniff`
  - `X-Frame-Options: DENY`

---

## 5. Functional Test Battery over HTTPS

Ten comprehensive integration tests were executed directly against the live reverse-proxy container stack over `https://localhost`.

| # | Test Target | Method & URI | Expected Result | Actual Result | Status |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **1** | Homepage Delivery | `GET /` (`text/html`) | HTTP 200 HTML bundle | HTTP 200 (626 bytes index.html) | **PASS** |
| **2** | SPA Deep Route Fallback | `GET /dataset` (`text/html`) | HTTP 200 index.html | HTTP 200 (Vite SPA Fallback) | **PASS** |
| **3** | Health Endpoint | `GET /api/health` | HTTP 200 healthy | HTTP 200 (`engine: Logistic Regression C=2.0`) | **PASS** |
| **4** | Spam Prediction | `POST /api/predict` | HTTP 200 label=spam | HTTP 200 (`spam prob: 0.8751`) | **PASS** |
| **5** | Ham Prediction | `POST /api/predict` | HTTP 200 label=ham | HTTP 200 (`ham prob: 0.8307`) | **PASS** |
| **6a**| Admin Auth (Missing Key) | `POST /api/model/threshold` | HTTP 401 Unauthorized | HTTP 401 Unauthorized | **PASS** |
| **6b**| Admin Auth (Invalid Key) | `POST /api/model/threshold` | HTTP 401 Unauthorized | HTTP 401 Unauthorized | **PASS** |
| **6c**| Admin Auth (Valid Key) | `POST /api/model/threshold` | HTTP 200 OK | HTTP 200 OK | **PASS** |
| **7** | Decision Threshold Update | `POST /api/model/threshold` | HTTP 200 threshold=0.52 | HTTP 200 (Updated & verified) | **PASS** |
| **8a**| Dataset Upload Validation | `POST /api/dataset/upload` (TXT) | HTTP 400 Bad Request | HTTP 400 (`Invalid file extension`) | **PASS** |
| **8b**| Dataset Upload Validation | `POST /api/dataset/upload` (CSV) | HTTP 200 OK | HTTP 200 (Records processed) | **PASS** |
| **9** | Dataset Reset Authorization | `POST /api/dataset/reset` | HTTP 200 OK | HTTP 200 (Curated baseline restored) | **PASS** |
| **10**| Rate Limiting Enforcement | `POST /api/predict` (Burst) | HTTP 429 Too Many Req | HTTP 429 at req #59 (`Retry-After: 55s`) | **PASS** |

---

## 6. Storage Volume Persistence Tests

To verify that runtime modifications survive container lifecycle operations without relying on ephemeral container layers:

1. **Dynamic Update:** Sent authenticated `POST /api/model/threshold` with payload `{"threshold": 0.72}`.
   - Endpoint returned HTTP 200 (`{"threshold": 0.72}`).
   - Direct volume inspection confirmed `/app/artifacts/threshold_config.json` contained `0.72`.
2. **Container Restart Test:**
   - Ran `docker compose restart sentinel-api`.
   - Waited for healthcheck recovery (`healthy`).
   - Queried `GET /api/model/threshold` -> returned `0.72` (**VERIFIED**).
3. **Container Re-creation Test:**
   - Ran `docker compose up -d --force-recreate sentinel-api` (destroying the container instance and replacing it with a brand new container ID).
   - Waited for healthcheck recovery (`healthy`).
   - Queried `GET /api/model/threshold` -> returned `0.72` (**VERIFIED**).
4. **Volume Permissions:**
   - Inspected `/app/artifacts` within container:
     ```text
     drwxrwx--- 2 sentinel sentinel   4096 Nov  3 18:00 .
     -rwxrwx--- 1 sentinel sentinel   1176 Oct 31 05:29 production_manifest.json
     -rwxrwx--- 1 sentinel sentinel 262880 Oct 31 05:13 production_model.joblib
     -rwxrwx--- 1 sentinel sentinel     74 Nov  3 18:06 threshold_config.json
     ```
   - UID `10001` has full read/write ownership without needing root privileges.
5. **Model Immutability:**
   - SHA-256 of `/app/artifacts/production_model.joblib` inside the container:
     `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b` (**MATCHES FROZEN MANIFEST**).

---

## 7. Fault Tolerance & Outage Recovery Tests

1. **API Backend Outage Simulation:**
   - Executed `docker compose stop sentinel-api`.
   - Queried `GET /api/health` via Caddy over HTTPS.
   - Caddy gracefully returned `HTTP 502 Bad Gateway` (no stack traces, no internal IP leakage).
   - Executed `docker compose start sentinel-api`.
   - Caddy active health checking auto-detected upstream recovery and resumed routing `HTTP 200 OK`.
2. **Proxy Outage Simulation:**
   - Executed `docker compose stop sentinel-proxy`.
   - Connection to `https://localhost` was immediately refused.
   - Backend port 8000 remained completely inaccessible.
   - Executed `docker compose start sentinel-proxy`.
   - Caddy immediately resumed serving TLS traffic with zero packet drops.
3. **Healthcheck Inspection:**
   - `docker inspect --format '{{json .State.Health}}' sentinel-api` verified:
     - `Status`: `"healthy"`
     - `FailingStreak`: `0`
     - Probe Command: Exit code `0`

---

## 8. Cryptographic Integrity & Regression Verification

### Artifact Cryptographic Hashes

| Artifact Path | Expected SHA-256 | Observed SHA-256 | Match |
| :--- | :--- | :--- | :---: |
| `artifacts/production_model.joblib` | `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b` | `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b` | **YES (100%)** |
| `data/processed/test_unified.csv` | `b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67aa1f81f6d760b517b8a` | `b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67aa1f81f6d760b517b8a` | **YES (100%)** |

### Test Suite Execution
- **Pytest Suite:** `python -m pytest tests -v`
  - **Results:** 83 passed, 0 failed, 1 warning in 11.18s (100% pass rate).
- **Frontend Build:** `npm run build`
  - **Results:** TypeScript compilation and Vite bundling completed in 3.25s (0 errors, 290.16 kB JS bundle).

---

## 9. Cleanup & Teardown Verification

Following verification, all test resources were destroyed:
- Ran `docker compose --env-file .env.test down -v`.
- Removed containers: `sentinel-api`, `sentinel-proxy`.
- Removed networks: `sentinel-internal`.
- Removed volumes: `sentinel-artifacts`, `sentinel-caddy-data`, `sentinel-caddy-config`.
- Permanently deleted temporary credentials file `.env.test`.
- Confirmed `docker ps -a` reports 0 dangling containers.

---

## 10. Audit Sign-Off

```
================================================================================
GATE VERDICT: DOCKER RUNTIME VERIFIED
Lead Security & Container Integration Auditor
SENTINEL Threat Intelligence Platform
================================================================================
```

