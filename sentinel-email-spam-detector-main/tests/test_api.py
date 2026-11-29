"""Integration tests for the SENTINEL FastAPI backend."""

import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

import os
client = TestClient(app, headers={"X-Admin-Key": os.getenv("SENTINEL_ADMIN_KEY", "sentinel-test-admin-key")})


def test_root_endpoint():
    """Verify service root returns status online."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "/docs" in data["documentation"]


def test_health_check():
    """Verify health endpoint returns status healthy and model_fitted True."""
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["model_fitted"] is True
    assert "Naive Bayes" in data["engine"]


def test_predict_threat():
    """Verify prediction endpoint on high-risk spam input."""
    payload = {
        "text": "Congratulations! You have won $1,000,000 in international lottery. Claim your cash prize now!"
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["label"] == "spam"
    assert data["confidence"] > 0.5
    assert data["probabilities"]["spam"] > data["probabilities"]["ham"]
    assert "top_indicators" in data
    assert isinstance(data["top_indicators"], list)


def test_predict_benign():
    """Verify prediction endpoint on legitimate business communication."""
    payload = {
        "text": "Hi team, please find attached the meeting minutes and slide deck from our morning sprint planning."
    }
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["label"] == "ham"
    assert data["confidence"] > 0.5
    assert data["probabilities"]["ham"] > data["probabilities"]["spam"]


def test_predict_empty_or_whitespace():
    """Verify graceful handling of blank text."""
    payload = {"text": "   "}
    response = client.post("/api/predict", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_empty"] is True
    assert data["label"] == "ham"


def test_evaluation_metrics():
    """Verify evaluate endpoint returns ground-truth scikit-learn metrics."""
    response = client.get("/api/evaluate")
    assert response.status_code == 200
    data = response.json()

    for metric in ["accuracy", "precision", "recall", "f1_score"]:
        assert metric in data
        assert 0.0 <= data[metric] <= 1.0

    assert "confusion_matrix" in data
    assert len(data["confusion_matrix"]) == 2
    assert "breakdown" in data
    bd = data["breakdown"]
    assert bd["true_negative"] + bd["false_positive"] + bd["false_negative"] + bd["true_positive"] == data["total_samples"]


def test_dataset_summary():
    """Verify dataset summary statistics endpoint."""
    response = client.get("/api/dataset/summary")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 80
    assert data["spam_count"] >= 30
    assert data["ham_count"] >= 30
    assert "source" in data


def test_dataset_records_query():
    """Verify pagination, search, and filtering in records endpoint."""
    response = client.get("/api/dataset/records?page=1&page_size=5")
    assert response.status_code == 200
    data = response.json()
    assert data["page"] == 1
    assert data["page_size"] == 5
    assert len(data["records"]) <= 5

    # Filter by class
    res_spam = client.get("/api/dataset/records?label=spam&page=1&page_size=10")
    assert res_spam.status_code == 200
    data_spam = res_spam.json()
    for rec in data_spam["records"]:
        assert rec["label"] == "spam"


def test_model_status():
    """Verify model status endpoint."""
    response = client.get("/api/model/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "active"
    assert data["model_fitted"] is True
    assert "alpha" in data


def test_model_retrain_valid():
    """Verify model retrain endpoint with custom hyperparameters."""
    config = {
        "test_size": 0.25,
        "alpha": 0.5,
        "ngram_max": 2,
        "max_features": 2500,
    }
    response = client.post("/api/model/retrain", json=config)
    assert response.status_code == 200
    data = response.json()
    assert "accuracy" in data
    assert "f1_score" in data


def test_model_retrain_invalid_hyperparameters():
    """Verify validation on invalid hyperparameters (e.g. test_size out of bounds)."""
    config = {
        "test_size": 0.85,  # Max allowed is 0.40
        "alpha": 0.5,
        "ngram_max": 2,
        "max_features": 2500,
    }
    response = client.post("/api/model/retrain", json=config)
    assert response.status_code == 422


def test_dataset_upload_invalid_extension():
    """Verify non-csv upload is rejected with 400 Bad Request."""
    files = {"file": ("malicious.exe", b"fake binary content", "application/octet-stream")}
    response = client.post("/api/dataset/upload", files=files)
    assert response.status_code == 400
    assert "Only .csv files are supported" in response.json()["detail"]


def test_dataset_upload_valid_csv_and_reset():
    """Verify valid CSV upload ingests and retrains, then resets cleanly."""
    csv_content = b"label,text\nspam,Urgent wire money immediately\nham,Meeting at 2pm in conference room\n"
    files = {"file": ("test_feed.csv", csv_content, "text/csv")}
    response = client.post("/api/dataset/upload", files=files)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 2

    # Reset back to default baseline corpus
    res_reset = client.post("/api/dataset/reset")
    assert res_reset.status_code == 200
    reset_data = res_reset.json()
    assert reset_data["total"] >= 80
