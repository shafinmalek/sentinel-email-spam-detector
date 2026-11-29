# ==============================================================================
# SENTINEL Mail Threat Intelligence Engine — Production Dockerfile
# ==============================================================================
# Multi-stage build:
# Stage 1: Build production React SPA bundle using Node.js
# Stage 2: Minimal hardened Python 3.12 runtime with non-root security context
# ==============================================================================

# ------------------------------------------------------------------------------
# STAGE 1: Frontend Build Tier
# ------------------------------------------------------------------------------
FROM node:20-alpine AS frontend-builder

WORKDIR /build

# Install dependencies first for layer caching
COPY frontend/package*.json ./
RUN npm ci --prefer-offline --no-audit || npm install --no-audit

# Copy frontend source and build static distribution
COPY frontend/ ./
RUN npm run build

# ------------------------------------------------------------------------------
# STAGE 2: Hardened Python Runtime Tier
# ------------------------------------------------------------------------------
FROM python:3.12-slim AS runtime

LABEL maintainer="SENTINEL Security Engineering <security@sentinel.internal>"
LABEL description="SENTINEL Mail Threat Intelligence Production API"
LABEL version="1.0.0"

# Set secure Python execution environment
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    ENVIRONMENT=production \
    WEB_CONCURRENCY=1 \
    PORT=8000

# Install minimal OS dependencies for health probes & TLS validation
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        curl \
        ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Create dedicated non-root application user and group (least privilege)
RUN groupadd -g 10001 sentinel && \
    useradd -u 10001 -g sentinel -m -s /sbin/nologin sentinel

WORKDIR /app

# Install pinned Python dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source code
COPY backend/ ./backend/
COPY src/ ./src/
COPY artifacts/ ./artifacts/
COPY data/sample_emails.csv ./data/sample_emails.csv
COPY data/processed/ ./data/processed/

# Copy compiled frontend distribution from Stage 1
COPY --from=frontend-builder /build/dist ./frontend/dist

# Ensure artifacts directory is writable by sentinel user for threshold persistence
RUN chown -R sentinel:sentinel /app && \
    chmod -R 750 /app && \
    chmod -R 770 /app/artifacts

# Declare volume mount point for persistent model artifacts and threshold state
VOLUME ["/app/artifacts"]

# Drop all root privileges
USER 10001:10001

# Expose internal API port (not published to host directly in production)
EXPOSE 8000

# Container healthcheck probe (polls /api/health dynamically using PORT or default 8000)
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD sh -c 'curl -f http://127.0.0.1:${PORT:-8000}/api/health || exit 1'

# Enforce single-worker execution mode, dynamically binding to Render's PORT or defaulting to 8000
CMD ["sh", "-c", "exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]

