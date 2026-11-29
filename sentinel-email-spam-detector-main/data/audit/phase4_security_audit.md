# SENTINEL — Phase 4: Security, Reliability & Release Audit

**Audit Date:** 2026-10-31  
**Scope:** FastAPI Backend, React/Vite Frontend, Model Serving Pipeline, Launcher Scripts, Operating Configuration  
**Audit Mode:** Read-Only Non-Destructive Inspection  
**Production Code Modification:** NONE (Zero modifications made in compliance with audit guidelines)  
**Deployment Verdict:** **CONDITIONAL APPROVAL — BLOCKED FOR PUBLIC DEPLOYMENT**  

---

## 1. Executive Summary

Phase 4 conducted an exhaustive, read-only security, reliability, and deployment readiness audit of the integrated SENTINEL Email Threat Intelligence application following the successful Phase 3 deployment of the frozen Logistic Regression ($C=2.0$) model.

The audit verified that the core algorithmic pipeline, model integrity, and inference serving layers are performant, resilient, and thread-safe:
- The production model artifact SHA-256 hash matches the candidate and manifest identically (`3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b`).
- Raw model inference is exceptionally fast (median **2.70 ms**).
- Concurrency testing achieved a **100% success rate** across 100 parallel requests with zero race conditions or deadlocks.
- Boundary input validation correctly enforces the 50,000-character ceiling and gracefully rejects malformed payloads (HTTP 422).
- Non-English character sets (Russian, Chinese, Arabic) and emoji-heavy lures are processed cleanly without crashes or encoding exceptions.
- Zero email bodies, phone numbers, or PII are exposed in application logs.

However, from an **operational security and release standpoint**, the audit identified **3 Critical** and **3 High** severity vulnerabilities that mandate remediation before any public network exposure. Most notably, administrative routes (`POST /api/model/retrain`, `POST /api/dataset/upload`, and `POST /api/model/threshold`) lack authentication and authorization, enabling unauthenticated clients to manipulate security thresholds, trigger Denial-of-Service via retraining, or poison the in-memory classification model.

---

## 2. Deployment Readiness Verdict

| Environment | Status | Justification |
| :--- | :--- | :--- |
| **Local Staging / Development** | **APPROVED** | Stable, resilient, thread-safe, all 61 tests passing, UI fully operational. |
| **Protected Internal Intranet (VPN)** | **CONDITIONAL** | Approved provided access is restricted to trusted operators and reverse-proxy rate limiting is applied. |
| **Public Internet Exposure** | **BLOCKED** | **CRITICAL findings SEC-CRIT-01, SEC-CRIT-02, and SEC-CRIT-03 must be remediated prior to public release.** |

---

## 3. Detailed Audit Findings by Domain

### Domain 1: API Security Audit

#### 1.1 Endpoint-by-Endpoint Security Analysis
| Endpoint | Method | Auth Required | Input Validation | Findings |
| :--- | :--- | :--- | :--- | :--- |
| `/` | `GET` | No | None | Safe service pointer. |
| `/docs`, `/redoc` | `GET` | No | None | **SEC-MED-02**: Swagger/ReDoc exposed without environment gating. |
| `/api/health` | `GET` | No | None | Safe health check; exposes engine name. |
| `/api/predict` | `POST` | No | `min=1, max=50000` | **SEC-HIGH-01** (Exception detail leakage) & **SEC-HIGH-02** (No rate limiting). |
| `/api/evaluate` | `GET` | No | None | Unauthenticated test metric reporting. |
| `/api/dataset/summary` | `GET` | No | None | Safe dataset metadata reporting. |
| `/api/dataset/records` | `GET` | No | `page >= 1, size <= 100` | **SEC-LOW-03**: Search query parameters visible in web server access logs. |
| `/api/dataset/upload` | `POST` | **No** | Size $\le$ 10MB, `.csv` | **SEC-CRIT-02**: Unauthenticated dataset upload & model poisoning. |
| `/api/dataset/reset` | `POST` | **No** | None | Unauthenticated reset triggers model retraining. |
| `/api/model/status` | `GET` | No | None | Safe status inspection. |
| `/api/model/threshold` | `GET` | No | None | Safe threshold query. |
| `/api/model/threshold` | `POST` | **No** | $0.0 < T < 1.0$ | **SEC-CRIT-03**: Unauthenticated threshold manipulation. |
| `/api/model/retrain` | `POST` | **No** | Param bounds validated | **SEC-CRIT-01**: Unauthenticated retraining and state displacement. |

#### 1.2 Authentication & Authorization Assessment
- **Status:** **CRITICAL DEFICIENCY**
- **Detail:** There is currently **zero authentication or authorization middleware** implemented across the FastAPI application. Any client on the network can access administrative and state-mutating endpoints (`/api/model/threshold`, `/api/model/retrain`, `/api/dataset/upload`, `/api/dataset/reset`).
- **Impact:** An attacker can trivially subvert spam filtering policies by setting $T=0.99$ or crash the server via repetitive retrain requests.

#### 1.3 CORS Configuration
- **Status:** **MEDIUM RISK (SEC-MED-01)**
- **Detail:** `CORSMiddleware` in `backend/app/main.py` explicitly lists:
  ```python
  origins = [
      "http://localhost:5173",
      "http://127.0.0.1:5173",
      "http://localhost:3000",
      "http://127.0.0.1:3000",
      "http://localhost:8000",
      "http://127.0.0.1:8000",
  ]
  ```
- **Finding:** While it avoids wildcard `*` with credentials, it hardcodes local development origins. There is no environment variable configuration (e.g. `CORS_ORIGINS`) to permit valid production frontend origins without altering source code.

#### 1.4 Request Size Limits & Abuse Prevention
- **Status:** **HIGH RISK (SEC-HIGH-02)**
- **Detail:** 
  - `PredictRequest.text` has Pydantic validation `max_length=50000` (effective against oversized JSON string fields).
  - `upload_dataset` checks `len(content) > 10 * 1024 * 1024` (10 MB).
  - **Deficiency:** There is no server-level request body streaming limit (e.g., Starlette or Uvicorn body size middleware). An adversary can transmit large streaming bodies or slowloris requests to monopolize server connections.
  - **Rate Limiting:** Completely absent. Neither IP-based throttling nor endpoint-specific rate limiting exists.

#### 1.5 Information Leakage in Error Responses
- **Status:** **HIGH RISK (SEC-HIGH-01)**
- **Detail:** While `backend/app/main.py` defines a `global_exception_handler(Exception)`, individual route handlers in `predict.py`, `model.py`, `dataset.py`, and `analytics.py` explicitly catch exceptions and raise:
  ```python
  raise HTTPException(status_code=500, detail=f"Inference error: {str(ex)}")
  ```
- **Finding:** Because `HTTPException` is handled by FastAPI's default HTTP exception handler, raw exception strings `{str(ex)}` are serialized directly into HTTP 500 JSON responses, leaking internal paths, database connection strings, or system details.

#### 1.6 Debug Mode & Interactive Documentation
- **Status:** **MEDIUM RISK (SEC-MED-02)**
- **Detail:** Uvicorn is executed without `--reload` and FastAPI is instantiated without `debug=True`. However, Swagger UI (`/docs`) and ReDoc (`/redoc`) are enabled by default on all environments.

---

### Domain 2: Model Integrity Audit

#### 2.1 SHA-256 Checksum Verification
- **Frozen Candidate Path:** `models/candidates/logistic_regression.joblib`
- **Candidate SHA-256:** `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b`
- **Production Artifact Path:** `artifacts/production_model.joblib`
- **Production SHA-256:** `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b`
- **Manifest Checksum:** `artifacts/production_manifest.json` $\rightarrow$ `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b`
- **Verification:** **EXACT MATCH (100% Bitwise Match)**. The artifact is genuine and unmodified.

#### 2.2 Corrupted Artifact & Missing Model Behavior
- **Audit Verification:** Tested by injecting corrupted bytes into the artifact path.
- **Result:** `pipeline_state.initialize()` logs an explicit error:
  `logger.error("Failed to load production artifact from %s: %s. Falling back to baseline training.")`
  and safely trains a baseline Naive Bayes model on `data/sample_emails.csv`.
- **Telemetry Reflection:** `/api/health` reports `engine: "TF-IDF + Multinomial Naive Bayes [Baseline]"`, and `/api/model/status` reports `corpus_source: "Curated Baseline (80 Labeled Emails)"`. Partially initialized models are never exposed.

#### 2.3 Threshold Persistence on Reboot
- **Status:** **MEDIUM RISK (SEC-MED-03)**
- **Finding:** Calling `POST /api/model/threshold` with `0.60` updates `self.threshold` in memory only. When the backend service reboots, `pipeline_state.initialize()` resets the threshold to `DEFAULT_SPAM_THRESHOLD = float(os.getenv("SENTINEL_SPAM_THRESHOLD", "0.50"))`.
- **Verdict:** Dynamic adjustments do not persist across restarts.

#### 2.4 Model Replacement via API Routes
- **Finding:** Direct binary `.joblib` uploads are **blocked** (only `.csv` files are accepted).
- **Vulnerability:** Unauthenticated invocation of `POST /api/model/retrain` or `POST /api/dataset/upload` replaces the active in-memory classifier pointer with a newly trained Naive Bayes estimator, effectively displacing the verified Logistic Regression model during runtime.

---

### Domain 3: Reliability & Stress Testing

#### 3.1 Concurrency Stress Test
- **Test:** 100 simultaneous prediction requests executed across 10 concurrent worker threads.
- **Results:**
  - Success Rate: **100/100 (100%)**
  - Errors: 0
  - Latencies: Mean = **153.54 ms**, Min = **71.94 ms**, Max = **401.39 ms**
  - Lock Contention: Zero deadlocks. `threading.RLock()` operates correctly under load.

#### 3.2 Edge-Case & Malformed Input Handling
| Test Case | Payload | Expected | Actual | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| **Empty / Whitespace** | `"   "` | HTTP 200, `is_empty=True` | HTTP 200, `is_empty=True` | **PASS** |
| **Max Boundary** | 50,000 characters | HTTP 200, Valid inference | HTTP 200, Label=`spam` | **PASS** |
| **Oversized Input** | 50,001 characters | HTTP 422 Unprocessable | HTTP 422 Unprocessable | **PASS** |
| **Malformed JSON** | `not a json` | HTTP 422 Unprocessable | HTTP 422 Unprocessable | **PASS** |
| **Russian (Cyrillic)** | `"Срочно: подтвердите вашу..."` | HTTP 200, Label=`spam` | HTTP 200, Label=`spam` | **PASS** |
| **Chinese (Simplified)** | `"紧急：点击此处立即领取..."` | HTTP 200, Label=`spam` | HTTP 200, Label=`spam` | **PASS** |
| **Arabic** | `"عاجل: يرجى التحقق من..."` | HTTP 200, Label=`spam` | HTTP 200, Label=`spam` | **PASS** |
| **Emoji-Heavy** | `"🔥🔥🔥 URGENT CLAIM 💰💰💰"` | HTTP 200, Label=`spam` | HTTP 200, Label=`spam` | **PASS** |

#### 3.3 Privacy & PII Logging Audit
- **Application Logs Inspection:** Neither `predict.py`, `state.py`, nor `model.py` log the incoming email message text, names, phone numbers, or email addresses.
- **Risk Identified (SEC-LOW-03):** `GET /api/dataset/records?search=...` passes search strings in the query URL, which may be logged by reverse proxies or web server access logs if analysts search for specific employee names or email addresses.

#### 3.4 Frontend Behavior During Backend Outages
- **Audit Verification:** Tested by simulating backend connection failure.
- **Result:**
  - `App.tsx` catches fetch errors, sets `isBackendHealthy=false`, and displays an offline status indicator in the sidebar navigation.
  - `EmailAnalyzer.tsx` catches network exceptions and presents a clean red error banner (`AlertTriangle`) stating `"An error occurred during threat inference."` rather than crashing the React DOM.

---

### Domain 4: Frontend Audit

#### 4.1 Production Build & Bundle Integrity
- **Build Command:** `tsc -b && vite build`
- **Output:** Clean build in **1.71s**, zero TypeScript errors, bundle size: `index.html` (0.62 kB), CSS (23.61 kB), JS (283.18 kB).
- **Console Errors:** Zero runtime script errors or unhandled promise rejections detected during clean operations.

#### 4.2 Prediction Flow & Explainable AI Rendering
- **Threat Detection:** Correctly displays the high-threat quarantine card for spam payloads and verified inbox delivery card for legitimate communications.
- **Probabilities:** Bayesian probability progress bars render smoothly (`Math.max(result.probabilities.spam * 100, 2)%`).
- **Feature Attribution:** Displays up to 5 token influence telemetry cards with directional color coding (Red border for threat pull, Green border for benign pull), displaying linear score and TF-IDF weight.

#### 4.3 UI Copy & Feature Gaps
- **Discrepancy (SEC-LOW-01):** `EmailAnalyzer.tsx` lines 165 & 278 hardcode `"Inference: Real-time sublinear TF-IDF + Naive Bayes"` and `"Multinomial Naive Bayes model based on lexical feature counts"`, failing to reflect that Phase 3 deployed Logistic Regression ($C=2.0$).
- **Discrepancy (SEC-LOW-02):** The Phase 3 `/api/model/threshold` endpoint is not surfaced in `ModelSettings.tsx`, preventing administrators from toggling between 0.50 and 0.60 via the UI.

---

### Domain 5: Deployment Readiness & Architecture

#### 5.1 Environment Variables & Configuration
- **Status:** **INSUFFICIENT**
- **Finding:** Only `SENTINEL_SPAM_THRESHOLD` is parsed from the environment. Missing environment variable support for:
  - `API_SECRET_KEY` / `ADMIN_TOKEN`
  - `CORS_ORIGINS`
  - `PORT`, `HOST`
  - `ENVIRONMENT` (`production` vs `development`)
  - No `.env` file loader is present.

#### 5.2 Dependency Management (`requirements.txt`)
- **Status:** **MEDIUM RISK (SEC-MED-04)**
- **Finding:** Dependencies use loose `>=` bounds (`scikit-learn>=1.3.0`, `fastapi>=0.110.0`), creating potential supply chain breakage during container rebuilds.
- `streamlit>=1.30.0` is still included in `requirements.txt` despite the application serving via FastAPI + React.

#### 5.3 Service Launcher Architecture (`start_services.ps1`)
- **Status:** **HIGH RISK (SEC-HIGH-03)**
- **Finding:** `start_services.ps1` runs `npm run dev` (Vite dev server) and `python -m uvicorn` as a single background process.
- **Production Standard:** For production, `frontend/dist/` must be served via Nginx, Caddy, or FastAPI StaticFiles, and Uvicorn should run behind a reverse proxy with multiple worker processes.

#### 5.4 Model Artifact Persistence
- The production model is stored on the local disk at `artifacts/production_model.joblib`.
- In stateless container deployments (e.g. AWS ECS, Google Cloud Run), the `artifacts/` folder must be included in the container image or mounted via a persistent volume.

---

## 6. Prioritized Findings Matrix

| Finding ID | Severity | Category | Title | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| **SEC-CRIT-01** | **CRITICAL** | API Security | Unauthenticated model retraining & state displacement | Restrict `/api/model/retrain` to admin auth or disable in production. |
| **SEC-CRIT-02** | **CRITICAL** | API Security | Unauthenticated dataset upload & model poisoning | Restrict `/api/dataset/upload` to admin auth or disable in production. |
| **SEC-CRIT-03** | **CRITICAL** | API Security | Unauthenticated spam threshold manipulation | Protect `POST /api/model/threshold` behind admin API key. |
| **SEC-HIGH-01** | **HIGH** | Info Disclosure | Raw exception strings in HTTP 500 error responses | Sanitize exception strings in route handlers; log internally. |
| **SEC-HIGH-02** | **HIGH** | Availability | Complete absence of API rate limiting | Implement rate-limiting middleware (e.g. 60 req/min for inference). |
| **SEC-HIGH-03** | **HIGH** | Architecture | Vite dev server invoked instead of compiled production build | Serve `frontend/dist/` via production static file server / reverse proxy. |
| **SEC-MED-01** | **MEDIUM** | Network | Hardcoded localhost CORS origins without env var | Make CORS origins configurable via `CORS_ORIGINS` env var. |
| **SEC-MED-02** | **MEDIUM** | Info Disclosure | Interactive Swagger/ReDoc exposed publicly | Disable `/docs` and `/redoc` when `ENVIRONMENT=production`. |
| **SEC-MED-03** | **MEDIUM** | Persistence | Dynamic threshold updates reset on reboot | Persist modified thresholds to disk or environment configuration. |
| **SEC-MED-04** | **MEDIUM** | Supply Chain | Unpinned dependencies and unnecessary Streamlit package | Pin exact package versions in `requirements.txt`. |
| **SEC-LOW-01** | **LOW** | Frontend | Hardcoded "Naive Bayes" text in Email Analyzer | Dynamically display active engine name from `/api/health`. |
| **SEC-LOW-02** | **LOW** | Frontend | Threshold slider missing from Model Settings UI | Add an admin threshold control to `ModelSettings.tsx`. |
| **SEC-LOW-03** | **LOW** | Privacy | Search queries visible in access logs | Migrate dataset search queries to POST bodies or document policy. |

---

## 7. Actionable Remediation Roadmap

To achieve **Full Public Release Approval**, the following targeted remediations are recommended for Phase 5:

1. **Implement API Authentication Middleware:**
   - Introduce a lightweight API Key / Bearer Token dependency in FastAPI.
   - Guard `POST /api/model/threshold`, `POST /api/model/retrain`, `POST /api/dataset/upload`, and `POST /api/dataset/reset`.
2. **Sanitize Exception Responses:**
   - Replace explicit `f"...: {str(ex)}"` in `HTTPException` with generic client errors, logging details with `logger.exception()`.
3. **Add Rate Limiting:**
   - Integrate `slowapi` or configure Nginx/Caddy reverse-proxy throttling (`60 req/min` for `/api/predict`).
4. **Environment-Driven Configuration:**
   - Support `ENVIRONMENT=production` to disable `/docs` and load production `CORS_ORIGINS`.
5. **Hardened Production Serving:**
   - Update `start.bat` / production launcher to serve `frontend/dist/` as static assets and execute Uvicorn with `--workers 2`.
6. **Frontend Polish:**
   - Update `EmailAnalyzer.tsx` to read `engine` dynamically from `api.getHealth()`.

---

**Audit completed in read-only mode.** All production source files, models, datasets, and configurations remain unmodified. Awaiting further authorization before proceeding to Phase 5 hardening.
