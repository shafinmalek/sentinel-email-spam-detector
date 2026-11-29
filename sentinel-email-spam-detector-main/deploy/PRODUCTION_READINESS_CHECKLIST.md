# SENTINEL // Production Readiness Checklist & Deployment Gates

**Document ID:** `CHECKLIST-SENTINEL-PRD-01`  
**System Version:** v1.0.0  
**Phase:** Phase 7 Controlled Deployment Preparation  
**Target Environment:** Production Infrastructure  

---

## Instructions for Operations & Deployment Engineers

Every check below represents a hard deployment gate. **All items must be confirmed and initialed before authorizing live public network traffic.** If any item fails, hold deployment and consult [`deploy/PRODUCTION_ROLLBACK_RUNBOOK.md`](file:///c:/Users/bhavs/OneDrive/Desktop/Project/EMAIL%20SPAM%20DETECTION/email-spam-detector/deploy/PRODUCTION_ROLLBACK_RUNBOOK.md).

---

## Category 1: Model & Cryptographic Data Integrity

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-MDL-01** | Production Model Binary Hash | SHA-256 is `3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b` | [ ] | PASS |
| **GATE-MDL-02** | Evaluation Test Split Hash | SHA-256 is `b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67aa1f81f6d760b517b8a` | [ ] | PASS |
| **GATE-MDL-03** | Manifest Verification | `artifacts/production_manifest.json` matches active model metadata | [ ] | PASS |
| **GATE-MDL-04** | Active Classifier Algorithm | Logistic Regression ($C=2.0$, L2 penalty, TF-IDF max_features=3000) | [ ] | PASS |
| **GATE-MDL-05** | Baseline Spam Threshold | Default initialized to `0.50` | [ ] | PASS |

---

## Category 2: Application Logic & Test Automation

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-APP-01** | Backend Test Suite (Project Root) | 83/83 passed, 0 failures, exit code `0` | [ ] | PASS |
| **GATE-APP-02** | Backend Test Suite (Parent Root) | 83/83 passed, 0 failures, exit code `0` (`SEC-REAUDIT-08` verified) | [ ] | PASS |
| **GATE-APP-03** | Frontend Production Build | `npm run build` exits `0`, 0 TypeScript errors, bundle size $\le 300\text{ kB}$ | [ ] | PASS |
| **GATE-APP-04** | Single-Worker Enforcement | Startup halts with `RuntimeError` if `WEB_CONCURRENCY > 1` | [ ] | PASS |
| **GATE-APP-05** | Production Mode API Docs | `/docs`, `/redoc`, and `/openapi.json` return `HTTP 404 Not Found` | [ ] | PASS |
| **GATE-APP-06** | Generic Error Sanitization | Unhandled server exceptions return generic 500 without stack trace | [ ] | PASS |

---

## Category 3: Network Security & Reverse Proxy

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-NET-01** | Public Port Isolation | Only ports `80` (HTTP) and `443` (HTTPS) are open to public internet | [ ] | PENDING |
| **GATE-NET-02** | Backend Port 8000 Protection | Port `8000` is strictly bound to loopback/internal container bridge; unreachable externally | [ ] | PENDING |
| **GATE-NET-03** | TLS 1.3 Enforcement | Reverse proxy enforces TLS 1.3 only; legacy TLS 1.0/1.1 disabled | [ ] | PENDING |
| **GATE-NET-04** | HTTP-to-HTTPS Redirection | Cleartext HTTP requests receive automated `301 Moved Permanently` | [ ] | PENDING |
| **GATE-NET-05** | HSTS Header Header | `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload` | [ ] | PENDING |
| **GATE-NET-06** | Trusted Proxy Whitelist | `TRUST_PROXY=true` and `TRUSTED_PROXIES` whitelists proxy subnet | [ ] | PENDING |
| **GATE-NET-07** | Client IP Spoofing Blocked | Untrusted clients cycling `X-Forwarded-For` are throttled on 61st request | [ ] | PASS |

---

## Category 4: Secrets & Access Control

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-SEC-01** | Admin Key Generation | 256-bit CSPRNG token generated via `secrets.token_urlsafe(32)` | [ ] | PENDING |
| **GATE-SEC-02** | Zero Secrets in Git | `git status --ignored` confirms `.env.production` is untracked | [ ] | PASS |
| **GATE-SEC-03** | Zero Secrets in Frontend Assets | Frontend build grep confirms no API keys or secrets in static chunks | [ ] | PASS |
| **GATE-SEC-04** | Zero Secrets in Docker Images | Docker build arguments and history contain zero hardcoded secrets | [ ] | PASS |
| **GATE-SEC-05** | Admin Auth Fail-Closed | Unconfigured `SENTINEL_ADMIN_KEY` returns `HTTP 403 Forbidden` | [ ] | PASS |
| **GATE-SEC-06** | Constant-Time Comparison | Admin key comparison uses `secrets.compare_digest` | [ ] | PASS |

---

## Category 5: Storage & Persistence

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-STR-01** | Persistent Volume Mount | `/app/artifacts` mounted to host directory or named Docker volume | [ ] | PENDING |
| **GATE-STR-02** | Volume Permissions | Directory owned by non-root UID 10001 with read/write access (770) | [ ] | PENDING |
| **GATE-STR-03** | Cold Restart Recovery | Updated threshold survives container/service termination and restart | [ ] | PASS |
| **GATE-STR-04** | Unwritable Storage Handling | Intercepts `OSError`, returns HTTP 500 with actionable error | [ ] | PASS |
| **GATE-STR-05** | Pre-Deployment Artifact Backup | `sentinel_artifacts_backup_*.tar.gz` created and archived | [ ] | PENDING |

---

## Category 6: Rate Limiting & DoS Protection

| Gate ID | Verification Check | Expected Result | Verified By | Status |
| :--- | :--- | :--- | :---: | :---: |
| **GATE-RAT-01** | Prediction Rate Limit | `POST /api/predict`: 60 requests / minute quota verified (HTTP 429) | [ ] | PASS |
| **GATE-RAT-02** | Threshold Rate Limit | `POST /api/model/threshold`: 10 requests / minute quota verified (HTTP 429) | [ ] | PASS |
| **GATE-RAT-03** | Dataset Upload Rate Limit | `POST /api/dataset/upload`: 5 requests / hour quota verified (HTTP 429) | [ ] | PASS |
| **GATE-RAT-04** | Dataset Reset Rate Limit | `POST /api/dataset/reset`: 2 requests / hour quota verified (HTTP 429) | [ ] | PASS |
| **GATE-RAT-05** | Retraining Rate Limit | `POST /api/model/retrain`: 2 requests / hour quota verified (HTTP 429) | [ ] | PASS |
| **GATE-RAT-06** | Retry-After Header | Rate-limited responses include valid `Retry-After: <seconds>` header | [ ] | PASS |

---

## Final Operational Sign-Off

```
[ ] Pre-flight checks passed by Lead Security Auditor: __________________  Date: ___________
[ ] Infrastructure gates verified by Operations Lead:   __________________  Date: ___________
[ ] Production Go-Live Authorization by System Owner:   __________________  Date: ___________
```

