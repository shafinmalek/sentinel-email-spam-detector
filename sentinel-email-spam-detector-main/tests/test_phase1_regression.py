"""Regression test suite for Phase 1 Preprocessing Hardening in SENTINEL.

Validates:
1. Normal business communication
2. Password reset notifications
3. Adversarial phishing links with friendly greetings
4. Currency and invoice messages
5. Negation preservation
6. Empty, whitespace, and non-English inputs
7. Concurrent initialization, prediction, and retraining (RLock thread safety)
8. Incompatible model loading prevention
"""

import threading
import concurrent.futures
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from src.data_loader import load_data, split_data
from src.model import SpamClassifier, preprocess_email_text
from backend.app.main import app
from backend.app.state import pipeline_state

client = TestClient(app)


@pytest.fixture(scope="module")
def trained_classifier():
    """Trained classifier on baseline dataset for regression verification."""
    df = load_data()
    X_train, _, y_train, _ = split_data(df, test_size=0.2, random_state=42)
    clf = SpamClassifier(alpha=0.5, max_features=3000)
    clf.train(X_train, y_train)
    return clf


def test_normal_business_emails(trained_classifier):
    """Verify standard benign business communications classify as HAM with high confidence."""
    emails = [
        "Hi team, please find attached the meeting minutes and slide deck from this morning's sprint planning session.",
        "Hey Alex, are we still meeting for lunch at 12:30 today? Let me know if that restaurant downtown works.",
        "Attached is the updated project roadmap and architecture diagram reflecting the feedback from yesterday's design review.",
    ]
    for email in emails:
        res = trained_classifier.predict(email)
        assert res["label"] == "ham", f"Expected 'ham' for business email: {email}"
        assert res["confidence"] > 0.5


def test_password_reset_notifications(trained_classifier):
    """Verify legitimate password reset notifications are not falsely flagged as spam."""
    email = "We received a request to reset your password. If you made this request, enter verification code 839201 into your browser."
    res = trained_classifier.predict(email)
    # Must have reasonable ham probability or not be aggressively flagged
    assert res["probabilities"]["ham"] >= 0.45, f"Ham probability too low for reset email: {res['probabilities']}"


def test_phishing_with_friendly_greetings(trained_classifier):
    """Verify adversarial phishing attempting camouflage with 'Hi team' is detected as SPAM."""
    adversarial_email = (
        "Hi team, hope everyone is having a great sprint! Please click this link to verify your "
        "Bank of America credentials immediately or account will be suspended: http://secure-bofa-login.net"
    )
    res = trained_classifier.predict(adversarial_email)
    assert res["label"] == "spam", f"Phishing attack bypassed filter! Got: {res}"
    assert res["probabilities"]["spam"] > 0.55


def test_currency_and_invoice_messages(trained_classifier):
    """Verify legitimate invoices classify as HAM, while extortion scams classify as SPAM."""
    legit_invoice = (
        "Hi accountant, please review the vendor invoice for $4,500 due today. "
        "Let me know if we can release the payment schedule."
    )
    res_legit = trained_classifier.predict(legit_invoice)
    assert res_legit["label"] == "ham", f"Legitimate invoice falsely flagged as spam: {res_legit}"

    scam_invoice = (
        "Final Notice: Overdue payment for invoice #98124 of $14,850.00. Immediate wire transfer required "
        "to prevent legal escalation and immediate arrest. Settle balance here: http://pay-overdue-inv.biz"
    )
    res_scam = trained_classifier.predict(scam_invoice)
    assert res_scam["label"] == "spam", f"Scam invoice allowed through: {res_scam}"
    assert res_scam["confidence"] > 0.65


def test_negations_preservation():
    """Verify negations ('not', 'no', 'never', 'without') are preserved through preprocessing."""
    text = "We will not charge your card. No action required and never share your PIN without permission."
    processed = preprocess_email_text(text)
    # Ensure negations remain in preprocessed text
    for word in ["not", "no", "never", "without"]:
        assert word in processed.lower().split(), f"Negation '{word}' was removed!"


def test_empty_and_non_english_inputs(trained_classifier):
    """Verify strict validation on empty input and graceful handling of non-English text."""
    # Strict API validation rejects empty string with 422 Unprocessable Entity
    resp_empty = client.post("/api/predict", json={"text": ""})
    assert resp_empty.status_code == 422, f"Expected 422 for empty string, got {resp_empty.status_code}"

    # Whitespace only string returns graceful empty response
    resp_space = client.post("/api/predict", json={"text": "   "})
    assert resp_space.status_code == 200
    assert resp_space.json()["is_empty"] is True

    # Non-English Spanish input
    spanish_text = "Hola estimado cliente, este es un mensaje importante sobre su cuenta bancaria."
    res_es = trained_classifier.predict(spanish_text)
    assert res_es["label"] in ["ham", "spam"]
    assert 0.0 <= res_es["confidence"] <= 1.0

    # Non-Latin Cyrillic input
    cyrillic_text = "Срочно подтвердите ваш аккаунт и получите бонус"
    res_cyr = trained_classifier.predict(cyrillic_text)
    assert res_cyr["label"] in ["ham", "spam"]
    assert 0.0 <= res_cyr["confidence"] <= 1.0


def test_concurrent_initialization_and_retraining():
    """Verify thread-safety and absence of deadlocks under concurrent requests."""
    errors = []

    def make_prediction(i):
        try:
            res = pipeline_state.predict(f"Test email body {i} regarding meeting and sprint notes.")
            assert "label" in res
        except Exception as e:
            errors.append(e)

    def trigger_retrain():
        try:
            res = pipeline_state.retrain(test_size=0.2, alpha=0.5, ngram_max=2, max_features=2500)
            assert "accuracy" in res
        except Exception as e:
            errors.append(e)

    # Run 15 concurrent threads mixing predictions and retraining
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = []
        for i in range(12):
            futures.append(executor.submit(make_prediction, i))
        futures.append(executor.submit(trigger_retrain))
        for i in range(12, 16):
            futures.append(executor.submit(make_prediction, i))

        concurrent.futures.wait(futures, timeout=15)

    assert len(errors) == 0, f"Concurrent execution produced errors: {errors}"


def test_model_incompatible_load(tmp_path):
    """Verify SpamClassifier.load strictly rejects incompatible or unfitted files."""
    import joblib

    # 1. Non-existent file
    with pytest.raises(FileNotFoundError):
        SpamClassifier.load(tmp_path / "non_existent.joblib")

    # 2. Corrupt object lacking pipeline
    corrupt_file = tmp_path / "corrupt.joblib"
    joblib.dump({"some": "dict"}, corrupt_file)
    with pytest.raises(ValueError, match="Incompatible model format"):
        SpamClassifier.load(corrupt_file)

    # 3. Valid SpamClassifier serialization works round-trip
    df = load_data()
    clf = SpamClassifier(alpha=1.0)
    clf.train(df["text"], df["label"])
    valid_file = tmp_path / "valid.joblib"
    clf.save(valid_file)

    loaded = SpamClassifier.load(valid_file)
    assert loaded.is_fitted
    pred_orig = clf.predict("Test email")
    pred_loaded = loaded.predict("Test email")
    assert pred_orig["label"] == pred_loaded["label"]
    assert pred_orig["confidence"] == pred_loaded["confidence"]
