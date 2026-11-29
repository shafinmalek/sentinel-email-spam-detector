# SENTINEL // Production Reverse Proxy & TLS Deployment Guide

This directory contains production reverse proxy configurations for the **SENTINEL Mail Threat Intelligence API**.

---

## 1. Architecture Overview

```
                      INTERNET (Public Network)
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │  HTTPS Port 443 (TLS 1.3) │
                    │  HTTP  Port 80  (301 Redir)│
                    └─────────────┬─────────────┘
                                  │
                                  ▼
                    ┌───────────────────────────┐
                    │    Reverse Proxy Tier     │
                    │      (Nginx / Caddy)      │
                    │  - Terminates TLS 1.3     │
                    │  - Enforces HSTS & CSP    │
                    │  - Sanitizes Client IP    │
                    └─────────────┬─────────────┘
                                  │ Loopback Only (127.0.0.1:8000)
                                  ▼
                    ┌───────────────────────────┐
                    │    FastAPI ASGI Backend   │
                    │  - Uvicorn (--workers 1)  │
                    │  - Serves static dist/    │
                    │  - Rate Limiter & Auth    │
                    └───────────────────────────┘
```

> [!IMPORTANT]
> **Transport Security Notice:**  
> HTTPS and TLS 1.3 are **NOT active** until a reverse proxy is deployed and bound to a live, valid Domain Name System (DNS) record with verified certificates. Under no circumstances should backend port 8000 be opened directly to public networks.

---

## 2. Option A: Caddy Deployment (Recommended)

Caddy automatically provisions, maintains, and renews TLS certificates via Let's Encrypt / ZeroSSL without manual cron jobs.

### Step 1: Install Caddy
On Ubuntu / Debian:
```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update
sudo apt install caddy
```

### Step 2: Configure Environment
Copy `deploy/caddy/Caddyfile` to `/etc/caddy/Caddyfile`. Replace `{$DOMAIN_NAME}` with your actual domain name:
```bash
export DOMAIN_NAME="sentinel.yourcorp.com"
sudo caddy fmt --overwrite /etc/caddy/Caddyfile
```

### Step 3: Start Caddy Service
```bash
sudo systemctl enable --now caddy
sudo systemctl reload caddy
```

---

## 3. Option B: Nginx + Certbot Deployment

For enterprise environments standardized on Nginx:

### Step 1: Install Nginx & Certbot
```bash
sudo apt update
sudo apt install -y nginx certbot python3-certbot-nginx
```

### Step 2: Configure Nginx Virtual Host
1. Copy `deploy/nginx/sentinel.conf` to `/etc/nginx/sites-available/sentinel.conf`.
2. Substitute `${DOMAIN_NAME}` with your real domain:
   ```bash
   sed -i 's/${DOMAIN_NAME}/sentinel.yourcorp.com/g' /etc/nginx/sites-available/sentinel.conf
   ```
3. Enable the site:
   ```bash
   sudo ln -s /etc/nginx/sites-available/sentinel.conf /etc/nginx/sites-enabled/
   sudo nginx -t
   ```

### Step 3: Provision TLS Certificates via Certbot
```bash
sudo certbot --nginx -d sentinel.yourcorp.com --preferred-challenges http
```

### Step 4: Verify Automated Renewal
Certbot installs a systemd timer for automatic renewal. Verify renewal:
```bash
sudo certbot renew --dry-run
```

---

## 4. Host Firewall Configuration (UFW)

Enforce strict network isolation so that port 8000 is accessible **only** from `127.0.0.1`:

```bash
# Allow SSH, HTTP, and HTTPS
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp

# Block direct external access to FastAPI backend port 8000
sudo ufw deny 8000/tcp

# Enable firewall
sudo ufw enable
sudo ufw status verbose
```

---

## 5. Application Environment Configuration

In `.env` for the SENTINEL application:

```bash
# Set production mode (disables /docs, /redoc, /openapi.json)
ENVIRONMENT=production

# Trust proxy IP extraction
TRUST_PROXY=true

# Explicitly whitelist local reverse proxy IP
TRUSTED_PROXIES=127.0.0.1,::1

# Enforce single worker
WEB_CONCURRENCY=1

# Configure CORS for the production FQDN
CORS_ORIGINS=https://sentinel.yourcorp.com

# Cryptographically strong secret key
SENTINEL_ADMIN_KEY=<generate-via-secrets-token_urlsafe-32>
```

---

## 6. Pre-Flight Production Verification

Prior to declaring the deployment live, run the following tests from an external machine:

```bash
# 1. Verify HTTP-to-HTTPS redirect
curl -I http://sentinel.yourcorp.com
# Expected: HTTP/1.1 301 Moved Permanently -> Location: https://sentinel.yourcorp.com/

# 2. Verify TLS 1.3 and HSTS headers
curl -I https://sentinel.yourcorp.com
# Expected: Strict-Transport-Security: max-age=31536000; includeSubDomains; preload

# 3. Verify backend port 8000 is NOT reachable externally
curl -I --connect-timeout 5 http://sentinel.yourcorp.com:8000
# Expected: Connection refused or timeout

# 4. Verify Swagger UI is disabled in production
curl -I https://sentinel.yourcorp.com/docs
# Expected: HTTP/2 404 Not Found
```

