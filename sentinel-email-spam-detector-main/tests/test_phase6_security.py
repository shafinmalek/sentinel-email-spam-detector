"""Phase 6.1 Security Verification and Remediation Test Suite.

Comprehensive tests covering all Phase 6 & 6.1 remediations:
1. X-Forwarded-For spoofing defense:
   - Spoofed XFF headers from untrusted clients are strictly ignored
   - Trusted proxy acceptance when peer IP matches TRUSTED_PROXIES
   - Rejection of malformed proxy configuration at startup
   - Rate limit bypass attempts fail
2. Process concurrency:
   - Single-worker configuration enforced; multi-worker rejected
3. Dataset management:
   - POST /api/dataset/reset enforced with limiter_retrain (HTTP 429 + Retry-After)
   - Dataset upload and reset require valid admin credentials
4. Storage persistence:
   - Explicit HTTP 500 error raised when disk storage is unwritable
5. Frontend and model integrity:
   - Zero admin secrets in frontend assets or browser storage APIs
   - Production model SHA-256 and LogisticRegression C=2.0 uncompromised
"""

import hashlib
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch, mock_open
import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.main import app, check_worker_configuration
from backend.app.state import pipeline_state, PRODUCTION_MODEL_PATH, THRESHOLD_CONFIG_PATH
from backend.app.rate_limiter import (
    get_client_ip,
    parse_trusted_proxies,
    validate_proxy_configuration,
    limiter_predict,
    limiter_threshold,
    limiter_upload,
    limiter_retrain,
)

VALID_TEST_ADMIN_KEY = "sentinel-phase6-test-key"


@pytest.fixture(autouse=True)
def setup_test_environment():
    """Reset rate limiters and environment variables before every test."""
    os.environ["SENTINEL_ADMIN_KEY"] = VALID_TEST_ADMIN_KEY
    os.environ["TRUST_PROXY"] = "false"
    os.environ["TRUSTED_PROXIES"] = ""
    os.environ.pop("WEB_CONCURRENCY", None)
    os.environ.pop("UVICORN_WORKERS", None)
    os.environ.pop("WORKERS", None)
    limiter_predict.reset()
    limiter_threshold.reset()
    limiter_upload.reset()
    limiter_retrain.reset()
    yield


# ==============================================================================
# 1. X-Forwarded-For Spoofing & Trusted Proxy Tests
# ==============================================================================

def test_spoofed_x_forwarded_for_ignored_when_proxy_untrusted():
    """Verify that by default (TRUST_PROXY=false), arbitrary X-Forwarded-For headers are ignored."""
    client = TestClient(app)
    limiter_predict.reset()

    # Client sends 60 requests with varying XFF headers
    for i in range(60):
        r = client.post(
            "/api/predict",
            json={"text": "Review operational email payload."},
            headers={"X-Forwarded-For": f"198.51.100.{i + 1}"},
        )
        assert r.status_code == 200

    # 61st request attempts to spoof a new IP address; must be BLOCKED because client peer is testclient
    r_breach = client.post(
        "/api/predict",
        json={"text": "Attempting rate limit evasion via spoofed XFF."},
        headers={"X-Forwarded-For": "203.0.113.99"},
    )
    assert r_breach.status_code == 429
    assert "Rate limit exceeded" in r_breach.json()["detail"]
    assert "Retry-After" in r_breach.headers


def test_trusted_proxy_forwarded_ip_accepted():
    """Verify that when client peer matches TRUSTED_PROXIES, forwarded client IP is honored."""
    with patch.dict(os.environ, {"TRUST_PROXY": "true", "TRUSTED_PROXIES": "127.0.0.1"}):
        client = TestClient(app, client=("127.0.0.1", 50000))
        limiter_predict.reset()

        # Dispatches from two distinct forwarded IPs through the trusted proxy
        # IP 1: 60 requests allowed
        for _ in range(60):
            r = client.post(
                "/api/predict",
                json={"text": "Inbound message."},
                headers={"X-Forwarded-For": "192.0.2.10"},
            )
            assert r.status_code == 200

        # IP 1 is now rate limited
        r_ip1_blocked = client.post(
            "/api/predict",
            json={"text": "Inbound message."},
            headers={"X-Forwarded-For": "192.0.2.10"},
        )
        assert r_ip1_blocked.status_code == 429

        # IP 2 through the same proxy has its own separate quota and succeeds
        r_ip2_allowed = client.post(
            "/api/predict",
            json={"text": "Inbound message from different client."},
            headers={"X-Forwarded-For": "192.0.2.20"},
        )
        assert r_ip2_allowed.status_code == 200


def test_invalid_proxy_ip_configuration_rejected_at_startup():
    """Verify that malformed IP or CIDR strings in TRUSTED_PROXIES raise ValueError."""
    with patch.dict(os.environ, {"TRUST_PROXY": "true", "TRUSTED_PROXIES": "127.0.0.1,999.999.999.999"}):
        with pytest.raises(ValueError, match="Malformed trusted proxy entry"):
            validate_proxy_configuration()

    with patch.dict(os.environ, {"TRUST_PROXY": "true", "TRUSTED_PROXIES": "10.0.0.0/99"}):
        with pytest.raises(ValueError, match="Malformed trusted proxy entry"):
            validate_proxy_configuration()


def test_trusted_proxies_cidr_matching():
    """Verify that CIDR notation in TRUSTED_PROXIES correctly matches subnets."""
    trusted = parse_trusted_proxies("10.0.0.0/8, 172.16.0.0/12, 192.168.1.0/24")
    assert len(trusted) == 3

    from backend.app.rate_limiter import is_ip_trusted
    assert is_ip_trusted("10.50.2.1", trusted) is True
    assert is_ip_trusted("172.20.10.5", trusted) is True
    assert is_ip_trusted("192.168.1.42", trusted) is True
    assert is_ip_trusted("192.168.2.42", trusted) is False
    assert is_ip_trusted("8.8.8.8", trusted) is False
    assert is_ip_trusted("not-an-ip", trusted) is False


# ==============================================================================
# 2. Concurrency & Multi-Worker Enforcement Tests
# ==============================================================================

def test_single_worker_enforced_multi_worker_rejected():
    """Verify that setting worker count > 1 raises a RuntimeError rejecting multi-worker configuration."""
    with patch.dict(os.environ, {"WEB_CONCURRENCY": "2"}):
        with pytest.raises(RuntimeError, match="Multi-worker configuration .* is unsupported"):
            check_worker_configuration()

    with patch.dict(os.environ, {"WORKERS": "4"}):
        with pytest.raises(RuntimeError, match="Multi-worker configuration .* is unsupported"):
            check_worker_configuration()

    # Single worker succeeds cleanly
    with patch.dict(os.environ, {"WEB_CONCURRENCY": "1"}):
        check_worker_configuration()


# ==============================================================================
# 3. Dataset Reset Rate Limiting & Admin Auth Tests
# ==============================================================================

def test_dataset_reset_rate_limiting_enforcement():
    """Verify that POST /api/dataset/reset is limited to 2 requests per hour."""
    limiter_retrain.reset()
    admin_client = TestClient(app, headers={"X-Admin-Key": VALID_TEST_ADMIN_KEY})

    # First 2 requests succeed
    r1 = admin_client.post("/api/dataset/reset")
    assert r1.status_code == 200

    r2 = admin_client.post("/api/dataset/reset")
    assert r2.status_code == 200

    # 3rd request breaches quota (2 per hour)
    r3 = admin_client.post("/api/dataset/reset")
    assert r3.status_code == 429
    assert "Rate limit exceeded for model_retrain" in r3.json()["detail"]
    assert "Retry-After" in r3.headers
    retry_seconds = int(r3.headers["Retry-After"])
    assert retry_seconds > 0


def test_dataset_reset_requires_admin_credentials():
    """Verify that POST /api/dataset/reset rejects unauthenticated calls with 401."""
    client = TestClient(app)
    r = client.post("/api/dataset/reset")
    assert r.status_code == 401


# ==============================================================================
# 4. Storage Persistence Failure Tests
# ==============================================================================

def test_persistent_storage_failure_returns_explicit_error():
    """Verify that unwritable threshold storage raises an explicit HTTP 500 error."""
    admin_client = TestClient(app, headers={"X-Admin-Key": VALID_TEST_ADMIN_KEY})

    with patch("builtins.open", side_effect=PermissionError("Permission denied: [Errno 13] /app/artifacts/threshold_config.json")):
        r = admin_client.post("/api/model/threshold", json={"threshold": 0.55})
        assert r.status_code == 500
        detail = r.json()["detail"]
        assert "Storage persistence failure" in detail
        assert "Ensure artifacts/ volume is mounted and writable" in detail


# ==============================================================================
# 5. Model Integrity & Frontend Storage Verification
# ==============================================================================

def test_production_model_sha256_and_hyperparameters_intact():
    """Verify that model artifact has not been replaced or altered."""
    manifest_path = PRODUCTION_MODEL_PATH.parent / "production_manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    with open(PRODUCTION_MODEL_PATH, "rb") as f:
        actual_sha = hashlib.sha256(f.read()).hexdigest()

    assert actual_sha == manifest["sha256"]
    assert actual_sha == "3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b"

    pipeline_state.classifier = None
    pipeline_state.df = None
    pipeline_state.initialize()

    from sklearn.linear_model import LogisticRegression
    clf = pipeline_state.classifier.pipeline.named_steps["classifier"]
    assert isinstance(clf, LogisticRegression)
    assert getattr(clf, "C") == 2.0


def test_no_admin_keys_in_browser_storage_or_frontend_bundle():
    """Verify that frontend assets and code do not store admin secrets in localStorage/sessionStorage."""
    frontend_explorer_ts = (PROJECT_ROOT / "frontend" / "src" / "pages" / "DatasetExplorer.tsx").read_text(encoding="utf-8")
    assert "localStorage" not in frontend_explorer_ts
    assert "sessionStorage" not in frontend_explorer_ts
    assert "setAdminKey('')" in frontend_explorer_ts  # Unmount cleanup

    dist_js_files = list((PROJECT_ROOT / "frontend" / "dist" / "assets").glob("*.js"))
    assert len(dist_js_files) > 0
    for js_file in dist_js_files:
        content = js_file.read_text(encoding="utf-8")
        assert "SENTINEL_ADMIN_KEY" not in content
        assert "CHANGE_ME" not in content
