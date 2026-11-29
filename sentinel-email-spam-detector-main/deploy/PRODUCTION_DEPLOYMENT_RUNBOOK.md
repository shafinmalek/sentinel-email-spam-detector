# SENTINEL // Production Deployment Runbook

**Document ID:** `RUNBOOK-SENTINEL-DEP-01`  
**System Version:** v1.0.0  
**Target Environment:** Production Linux Host (Bare Metal / Cloud VM / Containerized)  
**Security Classification:** Confidential — Operational Procedures  

---

## 1. System Overview & Architecture

SENTINEL is an enterprise-grade Mail Threat Intelligence Engine combining NLP token classification (Logistic Regression $C=2.0$, TF-IDF) with real-time explainability, rate-limiting, and hardened authentication.

```
                      INTERNET (Public Network)
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │  Port 80  (HTTP Redirect) │
                    │  Port 443 (TLS 1.3 HSTS)  │
                    └─────────────┬─────────────┘
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │    Reverse Proxy Tier     │
                    │   Caddy 2.x (Automated)   │
                    │  or Nginx (Enterprise)    │
                    │  - Terminates TLS 1.3     │
                    │  - Enforces HSTS & CSP    │
                    │  - Sanitizes Client IP    │
                    └─────────────┬─────────────┘
                                  │
                      Internal Network Only
                      (Port 8000 NOT Exposed)
                                  ▼
                    ┌───────────────────────────┐
                    │    FastAPI ASGI Backend   │
                    │  - Uvicorn (--workers 1)  │
                    │  - SlidingWindowLimiter   │
                    │  - PipelineState Model    │
                    │  - Serves frontend/dist   │
                    └─────────────┬─────────────┘
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │    Persistent Storage     │
                    │    /app/artifacts Mount   │
                    │  - production_model.joblib│
                    │  - threshold_config.json  │
                    │  - production_manifest    │
                    └───────────────────────────┘
```

> [!IMPORTANT]
> **Single-Worker Constraint:** SENTINEL v1.0 strictly requires execution with `--workers 1`. The sliding-window rate limiter and the `PipelineState` singleton reside in process memory. Spawning multiple workers creates memory divergence and rate limit multiplication. Horizontal scaling requires multi-container replicas with external state synchronization (v2.0).

---

## 2. Pre-Deployment Prerequisites

Prior to initiating deployment, verify all host prerequisites:

### 2.1 Host Infrastructure
- **Operating System:** Linux (Ubuntu 22.04 LTS, Debian 12, or RHEL 9 recommended).
- **Compute Sizing:** Minimum 2 vCPU, 2 GB RAM, 20 GB SSD storage.
- **Installed Software:**
  - Docker Engine $\ge 24.0$ & Docker Compose plugin $\ge 2.20$, **OR**
  - Python 3.12, Node.js 20, and Caddy $\ge 2.7$ / Nginx $\ge 1.22$.

### 2.2 Domain & DNS Verification
Verify that the registered Fully Qualified Domain Name (FQDN) resolves to the public server IP:
```bash
# Check DNS propagation
dig +short A sentinel.yourdomain.com
# Verify reverse DNS / ping
ping -c 2 sentinel.yourdomain.com
```

### 2.3 Cryptographic Artifact Verification
Before copying artifacts to the server, verify bitwise integrity of the release package:
```bash
# Verify production model SHA-256
sha256sum artifacts/production_model.joblib
# Expected: 3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b

# Verify evaluation dataset SHA-256
sha256sum data/processed/test_unified.csv
# Expected: b5b54402b37ed89fcba8f38a16d901bb678f4426b9b67aa1f81f6d760b517b8a
```
If hashes do not match, **ABORT DEPLOYMENT IMMEDIATELY**.

---

## 3. Secrets Configuration Procedure

> [!CAUTION]
> Never hardcode, commit, or bake secrets into source files, Dockerfiles, or git repositories.

### Step 3.1: Generate Production Administrative Key
Generate a 256-bit cryptographically secure random token using the operating system CSPRNG:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 3.2: Configure Production Environment File
On the target production host:
```bash
# Copy template
cp .env.production.example .env.production

# Populate real variables
cat << 'EOF' > .env.production
DOMAIN_NAME=sentinel.yourdomain.com
ENVIRONMENT=production
WEB_CONCURRENCY=1
TRUST_PROXY=true
TRUSTED_PROXIES=172.16.0.0/12,192.168.0.0/16,10.0.0.0/8,127.0.0.1,::1
CORS_ORIGINS=https://sentinel.yourdomain.com
SENTINEL_SPAM_THRESHOLD=0.50
SENTINEL_ADMIN_KEY=PASTE_YOUR_GENERATED_256BIT_SECRET_HERE
EOF

# Restrict file permissions to root/operator only
chmod 600 .env.production
```

---

## 4. Deployment Execution Procedures

### Option A: Containerized Stack via Docker Compose (Recommended)

1. **Clone Release Tag & Prepare Workspace:**
   ```bash
   git clone -b v1.0.0 https://github.com/your-org/email-spam-detector.git /opt/sentinel
   cd /opt/sentinel
   ```

2. **Verify `.dockerignore` and Permissions:**
   ```bash
   ls -la .env.production
   # Ensure .env.production is NOT tracked in git
   git status --ignored | grep .env.production
   ```

3. **Build and Launch Containerized Services:**
   ```bash
   docker compose --env-file .env.production up -d --build
   ```

4. **Verify Service Health:**
   ```bash
   docker compose ps
   # Expected status: sentinel-api (healthy), sentinel-proxy (running)
   ```

---

### Option B: Native Bare-Metal / Systemd Deployment

1. **Install Pinned Dependencies:**
   ```bash
   cd /opt/sentinel
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install --no-cache-dir -r requirements.txt
   ```

2. **Build Production Frontend:**
   ```bash
   cd /opt/sentinel/frontend
   npm ci
   npm run build
   cd /opt/sentinel
   ```

3. **Install Systemd Unit (`/etc/systemd/system/sentinel.service`):**
   ```ini
   [Unit]
   Description=SENTINEL Mail Threat Intelligence API
   After=network.target

   [Service]
   Type=simple
   User=sentinel
   Group=sentinel
   WorkingDirectory=/opt/sentinel
   EnvironmentFile=/opt/sentinel/.env.production
   ExecStart=/opt/sentinel/.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --workers 1
   Restart=always
   RestartSec=5s
   LimitNOFILE=65536

   [Install]
   WantedBy=multi-user.target
   ```

4. **Configure Host Reverse Proxy (Caddy):**
   ```bash
   sudo cp deploy/caddy/Caddyfile /etc/caddy/Caddyfile
   sudo sed -i 's/{$DOMAIN_NAME}/sentinel.yourdomain.com/g' /etc/caddy/Caddyfile
   sudo systemctl restart caddy
   sudo systemctl enable --now sentinel
   ```

---

## 5. Network Firewall Hardening

Enforce strict host firewalling to isolate backend port 8000:

```bash
# Configure UFW
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp comment "SSH Management"
sudo ufw allow 80/tcp comment "HTTP (Redirect to HTTPS)"
sudo ufw allow 443/tcp comment "HTTPS (TLS 1.3)"

# Explicitly ensure port 8000 cannot be reached externally
sudo ufw deny 8000/tcp comment "Block backend cleartext port"

sudo ufw enable
sudo ufw status verbose
```

---

## 6. Post-Deployment Verification & Smoke Testing

Execute this validation battery from an external workstation:

```bash
TARGET="sentinel.yourdomain.com"
ADMIN_KEY="YOUR_ADMIN_KEY"

# 1. Verify HTTP-to-HTTPS 301 redirection
curl -s -I "http://${TARGET}" | grep -i "Location: https://"
# Expected: Location: https://sentinel.yourdomain.com/

# 2. Verify TLS 1.3 negotiation
openssl s_client -connect "${TARGET}:443" -tls1_3 </dev/null 2>&1 | grep "Protocol  : TLSv1.3"
# Expected: Protocol : TLSv1.3

# 3. Verify HSTS header
curl -s -I "https://${TARGET}" | grep -i "Strict-Transport-Security"
# Expected: Strict-Transport-Security: max-age=31536000; includeSubDomains; preload

# 4. Verify API Documentation is disabled in production
curl -s -o /dev/null -w "%{http_code}\n" "https://${TARGET}/docs"
# Expected: 404

# 5. Verify Backend Port 8000 is unreachable externally
curl -s --connect-timeout 3 "http://${TARGET}:8000" || echo "BLOCKED_AS_EXPECTED"
# Expected: Timeout or connection refused (BLOCKED_AS_EXPECTED)

# 6. Verify Health Endpoint
curl -s "https://${TARGET}/api/health" | grep '"status":"healthy"'
# Expected: {"status":"healthy",...}

# 7. Smoke Test Prediction Endpoint
curl -s -X POST "https://${TARGET}/api/predict" \
  -H "Content-Type: application/json" \
  -d '{"text":"URGENT: Claim your prize now at http://malicious.link"}' | grep '"prediction":"spam"'
# Expected: JSON response with prediction 'spam'

# 8. Verify Admin Authentication Fail-Closed
curl -s -o /dev/null -w "%{http_code}\n" -X POST "https://${TARGET}/api/model/threshold" \
  -H "Content-Type: application/json" \
  -d '{"threshold":0.55}'
# Expected: 401 (Unauthorized)

curl -s -o /dev/null -w "%{http_code}\n" -X POST "https://${TARGET}/api/model/threshold" \
  -H "Content-Type: application/json" \
  -H "X-Admin-Key: ${ADMIN_KEY}" \
  -d '{"threshold":0.50}'
# Expected: 200 (Success)
```

---

## 7. Ongoing Monitoring & Incident Response

### Log Telemetry Locations
- **Container Logs:** `docker compose logs -f --tail=100 sentinel-api`
- **Reverse Proxy Logs:** `docker compose logs -f sentinel-proxy` or `/var/log/caddy/sentinel_access.log`
- **Audit Trails:** `/app/artifacts/`

### Metric Targets
- **Memory Consumption:** Baseline: ~250 MB. Alert if $>800\text{ MB}$.
- **CPU Utilization:** Baseline: $<5\%$. Alert if sustained $>80\%$ for $>5\text{ minutes}$.
- **Error Rates:** Alert if $5xx$ responses exceed $0.5\%$ of total traffic over a 5-minute window.

