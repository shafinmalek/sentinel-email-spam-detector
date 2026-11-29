"""Phase 5 Security Hardening and Reliability Verification Suite.

Tests:
1. Authentication & Authorization:
   - Missing admin credentials (401 Unauthorized)
   - Invalid admin credentials (401 Unauthorized)
   - Valid admin credentials via X-Admin-Key and Authorization Bearer (200 OK)
   - Unconfigured server key fails closed (403 Forbidden)
2. Rate Limiting:
   - Inference rate limit (60 req/min) enforcement and 429 Retry-After header
   - Threshold rate limit (10 req/min) enforcement
3. Information Disclosure:
   - Generic error messages in HTTP 500 responses (no stack trace or exception leakage)
4. Environment & Deployment Configuration:
   - Swagger / ReDoc disabled when ENVIRONMENT=production
   - Configurable CORS origins via CORS_ORIGINS
   - Threshold persistence across cold re-initialization
5. Model Integrity & Concurrency:
   - SHA-256 candidate vs production verification
   - Multi-threaded concurrent predictions without deadlocks
"""

import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import time
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app, get_cors_origins
from backend.app.state import pipeline_state, PRODUCTION_MODEL_PATH, THRESHOLD_CONFIG_PATH
from backend.app.rate_limiter import (
    limiter_predict,
    limiter_threshold,
    limiter_upload,
    limiter_retrain,
)

VALID_TEST_ADMIN_KEY = "sentinel-test-admin-key"
INVALID_TEST_ADMIN_KEY = "wrong-admin-secret-key-12345"


@pytest.fixture(autouse=True)
def setup_test_env():
    """Ensure test environment is initialized and rate limiters reset before each test."""
    os.environ["SENTINEL_ADMIN_KEY"] = VALID_TEST_ADMIN_KEY
    limiter_predict.reset()
    limiter_threshold.reset()
    limiter_upload.reset()
    limiter_retrain.reset()
    yield


# ==============================================================================
# 1. Authentication & Authorization Tests
# ==============================================================================

def test_missing_admin_credentials_returns_401():
    """Verify that all administrative endpoints reject requests missing credentials with 401."""
    unauth_client = TestClient(app)  # No default auth header

    # 1. Threshold modification
    r1 = unauth_client.post("/api/model/threshold", json={"threshold": 0.60})
    assert r1.status_code == 401, f"Expected 401, got {r1.status_code}"
    assert "Administrative credentials required" in r1.json()["detail"]
    assert "Bearer" in r1.headers.get("WWW-Authenticate", "")

    # 2. Model retraining
    r2 = unauth_client.post("/api/model/retrain", json={"test_size": 0.2, "alpha": 1.0})
    assert r2.status_code == 401

    # 3. Dataset upload
    dummy_csv = b"label,text\nspam,buy now\nham,hello\n"
    r3 = unauth_client.post(
        "/api/dataset/upload",
        files={"file": ("test.csv", dummy_csv, "text/csv")},
    )
    assert r3.status_code == 401

    # 4. Dataset reset
    r4 = unauth_client.post("/api/dataset/reset")
    assert r4.status_code == 401


def test_invalid_admin_credentials_returns_401():
    """Verify that requests with incorrect keys are rejected with 401 Unauthorized."""
    bad_header_client = TestClient(app, headers={"X-Admin-Key": INVALID_TEST_ADMIN_KEY})

    # Test via X-Admin-Key
    r1 = bad_header_client.post("/api/model/threshold", json={"threshold": 0.60})
    assert r1.status_code == 401
    assert "Invalid administrative credentials" in r1.json()["detail"]

    # Test via Authorization: Bearer
    bad_bearer_client = TestClient(app, headers={"Authorization": f"Bearer {INVALID_TEST_ADMIN_KEY}"})
    r2 = bad_bearer_client.post("/api/model/retrain", json={"test_size": 0.2, "alpha": 1.0})
    assert r2.status_code == 401
    assert "Invalid administrative credentials" in r2.json()["detail"]


def test_valid_admin_credentials_via_both_schemes():
    """Verify that both X-Admin-Key and Bearer authorization schemes are accepted."""
    # Scheme 1: X-Admin-Key header
    header_client = TestClient(app, headers={"X-Admin-Key": VALID_TEST_ADMIN_KEY})
    r1 = header_client.post("/api/model/threshold", json={"threshold": 0.55})
    assert r1.status_code == 200
    assert r1.json()["threshold"] == 0.55

    # Scheme 2: Authorization: Bearer header
    bearer_client = TestClient(app, headers={"Authorization": f"Bearer {VALID_TEST_ADMIN_KEY}"})
    r2 = bearer_client.post("/api/model/threshold", json={"threshold": 0.50})
    assert r2.status_code == 200
    assert r2.json()["threshold"] == 0.50


def test_unconfigured_admin_key_fails_closed():
    """Verify that if server has no admin key configured, access is refused with 403 Forbidden."""
    with patch.dict(os.environ, {"SENTINEL_ADMIN_KEY": ""}):
        client = TestClient(app, headers={"X-Admin-Key": "some-key"})
        r = client.post("/api/model/threshold", json={"threshold": 0.60})
        assert r.status_code == 403
        assert "Administrative access is disabled on this server" in r.json()["detail"]


# ==============================================================================
# 2. Rate Limiting Tests
# ==============================================================================

def test_predict_rate_limiting_enforcement_and_retry_after():
    """Verify that sending >60 prediction requests per minute from one IP triggers HTTP 429."""
    limiter_predict.reset()
    client = TestClient(app)
    custom_ip = "198.51.100.42"

    payload = {"text": "Routine operational inquiry regarding server maintenance schedule."}

    # First 60 requests succeed
    for _ in range(60):
        r = client.post(
            "/api/predict",
            json=payload,
            headers={"X-Forwarded-For": custom_ip},
        )
        assert r.status_code == 200

    # 61st request breaches quota
    r_breach = client.post(
        "/api/predict",
        json=payload,
        headers={"X-Forwarded-For": custom_ip},
    )
    assert r_breach.status_code == 429
    assert "Rate limit exceeded" in r_breach.json()["detail"]
    assert "Retry-After" in r_breach.headers
    retry_val = int(r_breach.headers["Retry-After"])
    assert retry_val >= 1


def test_threshold_rate_limiting_enforcement():
    """Verify that administrative threshold endpoint enforces 10 req/minute rate limit."""
    limiter_threshold.reset()
    admin_client = TestClient(
        app,
        headers={
            "X-Admin-Key": VALID_TEST_ADMIN_KEY,
            "X-Forwarded-For": "203.0.113.10",
        },
    )

    # 10 requests allowed
    for _ in range(10):
        r = admin_client.post("/api/model/threshold", json={"threshold": 0.50})
        assert r.status_code == 200

    # 11th request blocked
    r_breach = admin_client.post("/api/model/threshold", json={"threshold": 0.50})
    assert r_breach.status_code == 429
    assert "Rate limit exceeded for model_threshold" in r_breach.json()["detail"]


# ==============================================================================
# 3. Information Disclosure & Sanitization Tests
# ==============================================================================

def test_generic_http_error_responses_no_traceback_leakage():
    """Verify that internal exceptions return clean generic messages without leaking secrets or paths."""
    client = TestClient(app)

    sensitive_error_msg = "SecretTokenLeak: postgresql://admin:secretPass123@internal-db:5432/threats"

    with patch.object(pipeline_state, "predict", side_effect=RuntimeError(sensitive_error_msg)):
        resp = client.post("/api/predict", json={"text": "Review project progress."})
        assert resp.status_code == 500
        data = resp.json()
        assert data["detail"] == "An error occurred during threat inference."
        # Crucial check: Sensitive exception string must NOT appear in HTTP body
        assert "SecretTokenLeak" not in resp.text
        assert "secretPass123" not in resp.text
        assert "internal-db" not in resp.text


# ==============================================================================
# 4. Configuration & Deployment Hardening Tests
# ==============================================================================

def test_production_docs_disabled_in_production_environment():
    """Verify that Swagger UI and ReDoc are disabled when ENVIRONMENT=production."""
    from fastapi.testclient import TestClient

    with patch.dict(os.environ, {"ENVIRONMENT": "production"}):
        # Re-import main to trigger environment evaluation
        import importlib
        import backend.app.main as main_module
        importlib.reload(main_module)

        prod_client = TestClient(main_module.app)
        r_docs = prod_client.get("/docs")
        assert r_docs.status_code == 404

        r_redoc = prod_client.get("/redoc")
        assert r_redoc.status_code == 404

        r_openapi = prod_client.get("/openapi.json")
        assert r_openapi.status_code == 404

        # Reload back to development for remaining tests
        with patch.dict(os.environ, {"ENVIRONMENT": "development"}):
            importlib.reload(main_module)


def test_configurable_cors_origins():
    """Verify that CORS_ORIGINS environment variable is correctly parsed."""
    with patch.dict(os.environ, {"CORS_ORIGINS": "https://sentinel.corp.net, https://admin.sentinel.net"}):
        origins = get_cors_origins()
        assert "https://sentinel.corp.net" in origins
        assert "https://admin.sentinel.net" in origins
        assert len(origins) == 2


def test_threshold_disk_persistence():
    """Verify that threshold adjustments persist to artifacts/threshold_config.json."""
    admin_client = TestClient(app, headers={"X-Admin-Key": VALID_TEST_ADMIN_KEY})

    # Set threshold to 0.58
    r = admin_client.post("/api/model/threshold", json={"threshold": 0.58})
    assert r.status_code == 200

    assert THRESHOLD_CONFIG_PATH.exists()
    with open(THRESHOLD_CONFIG_PATH, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    assert cfg["threshold"] == 0.58
    assert "updated_at" in cfg

    # Simulate cold reboot by clearing state and reinitializing
    pipeline_state.classifier = None
    pipeline_state.df = None
    pipeline_state.threshold = 0.50
    pipeline_state.initialize()

    # Must have recovered 0.58 from disk
    assert pipeline_state.threshold == 0.58

    # Reset back to standard 0.50
    admin_client.post("/api/model/threshold", json={"threshold": 0.50})


# ==============================================================================
# 5. Model Integrity & Concurrency Regression Tests
# ==============================================================================

def test_production_model_sha256_uncompromised():
    """Verify that the production model artifact has not been modified or corrupted."""
    manifest_path = PRODUCTION_MODEL_PATH.parent / "production_manifest.json"
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    with open(PRODUCTION_MODEL_PATH, "rb") as f:
        actual_sha = hashlib.sha256(f.read()).hexdigest()

    assert actual_sha == manifest["sha256"]
    assert actual_sha == "3dfd587611f1dd2fb8d57b92d861a179bf528176a61b3f871dd5d0b4f82b398b"


def test_concurrent_multi_client_prediction_safety():
    """Verify high-concurrency prediction safety with distinct client IPs."""
    limiter_predict.reset()
    client = TestClient(app)

    samples = [
        "URGENT: Verify identity to release pending wire transfer.",
        "Team, quarterly budget spreadsheet is ready for sign-off.",
        "Exclusive limited-time promo: save 40% on enterprise subscriptions.",
        "Security Alert: Password change confirmed from Chrome on Windows.",
    ]

    def make_request(idx: int):
        # Distinct client IP prevents tripping the 60 req/min/IP limiter
        client_ip = f"172.16.0.{idx + 1}"
        sample = samples[idx % len(samples)]
        resp = client.post(
            "/api/predict",
            json={"text": sample},
            headers={"X-Forwarded-For": client_ip},
        )
        return resp.status_code, resp.json()["label"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(make_request, range(40)))

    status_codes = [r[0] for r in results]
    assert all(code == 200 for code in status_codes)
    assert len(results) == 40
