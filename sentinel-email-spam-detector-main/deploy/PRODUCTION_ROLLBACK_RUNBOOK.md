# SENTINEL // Production Rollback & Disaster Recovery Runbook

**Document ID:** `RUNBOOK-SENTINEL-ROL-01`  
**System Version:** v1.0.0  
**Target Environment:** Production Linux Host (Containerized & Native)  
**Security Classification:** Confidential — Operational Procedures  

---

## 1. Rollback Criteria & Triggers

Initiate immediate rollback procedures if any of the following conditions occur post-deployment:

| Trigger ID | Failure Condition | Severity | Maximum Response Window |
| :--- | :--- | :---: | :---: |
| **TRIG-01** | `/api/health` reports status `unhealthy` or HTTP $\ge 500$ continuously for $> 60\text{ seconds}$ | **P1 (Critical)** | $< 3\text{ minutes}$ |
| **TRIG-02** | Prediction latency exceeds $2000\text{ ms}$ on P95 for $> 5\text{ minutes}$ (inference freeze) | **P1 (Critical)** | $< 5\text{ minutes}$ |
| **TRIG-03** | Public traffic bypassing rate limiter or leaking cleartext error traces to client | **P1 (Critical)** | $< 2\text{ minutes}$ |
| **TRIG-04** | Container crashes repeatedly with `CrashLoopBackOff` or memory exhaustion ($> 1\text{ GB}$) | **P1 (Critical)** | $< 5\text{ minutes}$ |
| **TRIG-05** | Production model SHA-256 mismatch detected or model artifact corrupted | **P1 (Critical)** | Immediate |
| **TRIG-06** | Reverse proxy fails TLS negotiation or fails to obtain ACME certificate | **P2 (High)** | $< 10\text{ minutes}$ |

---

## 2. Immediate Containment Procedure (Circuit Breaker)

If the application is generating unhandled exceptions, leaking sensitive internal errors, or subject to active abuse during deployment:

### Step 2.1: Enable Reverse Proxy Maintenance Mode
Quickly divert public traffic to a static 503 maintenance page without tearing down the database or backend:

**For Caddy (`/etc/caddy/Caddyfile` or container Caddyfile):**
```caddy
{$DOMAIN_NAME} {
    respond "SENTINEL Maintenance Mode: Threat intelligence engine undergoing emergency maintenance. Please retry in 5 minutes." 503 {
        close
    }
}
```
Reload Caddy:
```bash
docker compose exec sentinel-proxy caddy reload
# OR for native:
sudo systemctl reload caddy
```

---

## 3. Containerized Rollback Procedure (Docker Compose)

### Step 3.1: Revert to Previous Image Release Tag
If deploying using versioned Docker images:
```bash
cd /opt/sentinel

# Stop failed deployment
docker compose down

# Point to previously verified stable image tag in .env.production
sed -i 's/IMAGE_TAG=.*/IMAGE_TAG=v0.9.9/g' .env.production

# Start stable container image stack
docker compose up -d

# Verify container health
docker compose ps
```

### Step 3.2: Revert to Previous Git Commit / Release Tag
If building locally from git:
```bash
cd /opt/sentinel

# Stop failed deployment
docker compose down

# Checkout last known good release tag
git checkout v0.9.9-stable

# Rebuild and start
docker compose --env-file .env.production up -d --build

# Verify container health
docker compose ps
```

---

## 4. Native / Systemd Rollback Procedure

### Step 4.1: Stop Failed Backend Service
```bash
sudo systemctl stop sentinel
```

### Step 4.2: Restore Previous Application Code
```bash
cd /opt/sentinel
git checkout v0.9.9-stable

# Reinstall pinned virtualenv dependencies if requirements changed
source .venv/bin/activate
pip install --no-cache-dir -r requirements.txt

# Rebuild frontend if assets changed
cd frontend && npm ci && npm run build && cd ..
```

### Step 4.3: Restart Application Service & Proxy
```bash
sudo systemctl start sentinel
sudo systemctl reload caddy  # or sudo systemctl reload nginx
sudo systemctl status sentinel
```

---

## 5. Artifact & Persistent Volume Restoration

If the production model (`artifacts/production_model.joblib`) or threshold state (`artifacts/threshold_config.json`) was corrupted or accidentally overwritten:

### Step 5.1: Stop Backend to Prevent Race Conditions
```bash
docker compose stop sentinel-api
# OR
sudo systemctl stop sentinel
```

### Step 5.2: Restore from Pre-Deployment Tarball
```bash
# Locate latest verified pre-deployment backup archive
BACKUP_FILE=$(ls -t /opt/sentinel/backups/sentinel_artifacts_backup_*.tar.gz | head -n 1)

echo "Restoring from: ${BACKUP_FILE}"
tar -xzvf "${BACKUP_FILE}" -C /opt/sentinel/
```

### Step 5.3: Cryptographically Verify Restored Model Artifact
```bash
RESTORED_HASH=$(sha256sum /opt/sentinel/artifacts/production_model.joblib | awk '{print $1}')
EXPECTED_HASH="3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b"

if [ "${RESTORED_HASH}" != "${EXPECTED_HASH}" ]; then
    echo "CRITICAL ERROR: Restored model hash mismatch! Expected: ${EXPECTED_HASH}, Got: ${RESTORED_HASH}"
    exit 1
else
    echo "SUCCESS: Model artifact cryptographic hash verified: ${RESTORED_HASH}"
fi
```

### Step 5.4: Restore Permissions & Restart Service
```bash
# Ensure correct ownership for non-root user (UID 10001)
chown -R 10001:10001 /opt/sentinel/artifacts
chmod -R 770 /opt/sentinel/artifacts

# Restart service
docker compose start sentinel-api
# OR
sudo systemctl start sentinel
```

---

## 6. Post-Rollback Verification Checklist

Following rollback execution, verify system integrity before reopening public traffic:

```bash
TARGET="sentinel.yourdomain.com"

# 1. Health Probe Verification
curl -f -s "https://${TARGET}/api/health" | grep '"status":"healthy"'

# 2. Prediction Engine Smoke Test
curl -s -X POST "https://${TARGET}/api/predict" \
  -H "Content-Type: application/json" \
  -d '{"text":"Standard business communication email."}' | grep '"prediction":"ham"'

# 3. Model Engine Verification
curl -s "https://${TARGET}/api/model/engine" | grep 'Logistic Regression'

# 4. Rate Limiting Active
# Confirm rate limiting returns 429 after 60 rapid prediction requests
```

---

## 7. Post-Incident Review & RCA Requirements

Once service stability is restored:
1. Preserve all crash logs:
   ```bash
   docker compose logs sentinel-api > /opt/sentinel/backups/postmortem_$(date +%Y%m%d_%H%M%S).log
   ```
2. Schedule a post-mortem review within 24 hours.
3. Update the deployment checklist and automated test suite with regression tests covering the failure condition.

