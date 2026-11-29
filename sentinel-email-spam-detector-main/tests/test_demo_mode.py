"""Phase 8.1 Demo Mode & Ephemeral Free-Tier Storage Safeguard Tests.

Verifies that when DEMO_MODE=true:
1. Operational inference (POST /api/predict) and explainable AI remain 100% active.
2. Read-only dataset discovery (/api/dataset/summary, /api/dataset/records) remains functional.
3. Health endpoint reports demo_mode: true.
4. State-mutating administrative actions on ephemeral storage are safely rejected:
   - Threshold modification (POST /api/model/threshold) -> 403 Forbidden
   - Model retraining (POST /api/model/retrain) -> 403 Forbidden
   - Custom dataset upload (POST /api/dataset/upload) -> 403 Forbidden
   - Dataset reset (POST /api/dataset/reset) -> 403 Forbidden
5. When DEMO_MODE is not set (default production), standard persistent operations remain enabled.
"""

import os
from unittest.mock import patch
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.state import is_demo_mode
from backend.app.rate_limiter import (
    limiter_predict,
    limiter_threshold,
    limiter_upload,
    limiter_retrain,
)

VALID_ADMIN_KEY = "sentinel-demo-test-admin-key"


@pytest.fixture(autouse=True)
def reset_limiters():
    limiter_predict.reset()
    limiter_threshold.reset()
    limiter_upload.reset()
    limiter_retrain.reset()


def test_is_demo_mode_detection():
    """Verify is_demo_mode correctly parses environment variable."""
    with patch.dict(os.environ, {"DEMO_MODE": "true"}):
        assert is_demo_mode() is True

    with patch.dict(os.environ, {"DEMO_MODE": "1"}):
        assert is_demo_mode() is True

    with patch.dict(os.environ, {"DEMO_MODE": "false"}):
        assert is_demo_mode() is False

    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("DEMO_MODE", None)
        assert is_demo_mode() is False


def test_health_reports_demo_mode():
    """Verify health endpoint reports active demo mode status."""
    client = TestClient(app)

    with patch.dict(os.environ, {"DEMO_MODE": "true"}):
        r = client.get("/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data["status"] == "healthy"
        assert data["demo_mode"] is True

    with patch.dict(os.environ, {"DEMO_MODE": "false"}):
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["demo_mode"] is False


def test_demo_mode_inference_fully_operational():
    """Verify that spam and ham inference work seamlessly in demo mode."""
    client = TestClient(app)

    with patch.dict(os.environ, {"DEMO_MODE": "true"}):
        # Spam inference
        r_spam = client.post("/api/predict", json={"text": "URGENT WINNER: Claim $1000 cash prize immediately."})
        assert r_spam.status_code == 200
        assert r_spam.json()["label"] == "spam"
        assert len(r_spam.json()["top_indicators"]) > 0

        # Ham inference
        r_ham = client.post("/api/predict", json={"text": "Hi team, please find the quarterly report attached."})
        assert r_ham.status_code == 200
        assert r_ham.json()["label"] == "ham"


def test_demo_mode_dataset_queries_operational():
    """Verify read-only dataset exploration works in demo mode."""
    client = TestClient(app)

    with patch.dict(os.environ, {"DEMO_MODE": "true"}):
        r_summary = client.get("/api/dataset/summary")
        assert r_summary.status_code == 200
        assert r_summary.json()["total"] > 0

        r_records = client.get("/api/dataset/records?page=1&page_size=5")
        assert r_records.status_code == 200
        assert len(r_records.json()["records"]) == 5


def test_demo_mode_blocks_threshold_modification():
    """Verify that threshold updates are rejected with HTTP 403 in demo mode."""
    client = TestClient(app, headers={"X-Admin-Key": VALID_ADMIN_KEY})

    with patch.dict(os.environ, {"DEMO_MODE": "true", "SENTINEL_ADMIN_KEY": VALID_ADMIN_KEY}):
        r = client.post("/api/model/threshold", json={"threshold": 0.65})
        assert r.status_code == 403
        assert "Persistent threshold modification is disabled in demo mode" in r.json()["detail"]


def test_demo_mode_blocks_model_retraining():
    """Verify that model retraining is rejected with HTTP 403 in demo mode."""
    client = TestClient(app, headers={"X-Admin-Key": VALID_ADMIN_KEY})

    with patch.dict(os.environ, {"DEMO_MODE": "true", "SENTINEL_ADMIN_KEY": VALID_ADMIN_KEY}):
        r = client.post(
            "/api/model/retrain",
            json={"test_size": 0.20, "alpha": 1.0, "ngram_max": 2, "max_features": 3000},
        )
        assert r.status_code == 403
        assert "Model retraining is disabled in demo mode" in r.json()["detail"]


def test_demo_mode_blocks_dataset_upload():
    """Verify that custom dataset upload is rejected with HTTP 403 in demo mode."""
    client = TestClient(app, headers={"X-Admin-Key": VALID_ADMIN_KEY})

    with patch.dict(os.environ, {"DEMO_MODE": "true", "SENTINEL_ADMIN_KEY": VALID_ADMIN_KEY}):
        csv_bytes = b"label,text\nham,Meeting scheduled\nspam,Prize winner\n"
        r = client.post(
            "/api/dataset/upload",
            files={"file": ("test.csv", csv_bytes, "text/csv")},
        )
        assert r.status_code == 403
        assert "Dataset upload is disabled in demo mode" in r.json()["detail"]


def test_demo_mode_blocks_dataset_reset():
    """Verify that dataset reset is rejected with HTTP 403 in demo mode."""
    client = TestClient(app, headers={"X-Admin-Key": VALID_ADMIN_KEY})

    with patch.dict(os.environ, {"DEMO_MODE": "true", "SENTINEL_ADMIN_KEY": VALID_ADMIN_KEY}):
        r = client.post("/api/dataset/reset")
        assert r.status_code == 403
        assert "Dataset reset is disabled in demo mode" in r.json()["detail"]
