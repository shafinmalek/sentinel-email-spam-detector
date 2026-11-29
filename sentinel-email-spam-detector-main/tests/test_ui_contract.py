"""UI regression and contract tests for Email Spam Detector.

Ensures that prediction contracts, probability distributions, telemetry keys,
and edge cases required by the frontend are strictly adhered to.
"""

import pytest
from src.data_loader import load_data, split_data, get_dataset_summary
from src.model import SpamClassifier


@pytest.fixture(scope="module")
def trained_pipeline():
    """Module-level trained pipeline for fast contract verification."""
    df = load_data()
    X_train, X_test, y_train, y_test = split_data(df, test_size=0.2, random_state=42)
    clf = SpamClassifier(alpha=1.0, max_features=3000)
    clf.train(X_train, y_train)
    clf.evaluate(X_test, y_test)
    return clf


def test_prediction_contract_keys(trained_pipeline):
    """Verify prediction result contains all UI required keys."""
    result = trained_pipeline.predict("Urgent: your account credentials are required.")
    required_keys = {"label", "confidence", "probabilities", "top_indicators", "is_empty"}
    assert required_keys.issubset(result.keys()), f"Missing keys in prediction contract: {result.keys()}"

    assert result["label"] in ["spam", "ham"]
    assert 0.0 <= result["confidence"] <= 1.0

    probs = result["probabilities"]
    assert "spam" in probs and "ham" in probs
    assert 0.0 <= probs["spam"] <= 1.0
    assert 0.0 <= probs["ham"] <= 1.0
    # Probabilities should sum to approximately 1.0
    assert pytest.approx(probs["spam"] + probs["ham"], rel=1e-2) == 1.0


def test_top_indicators_contract(trained_pipeline):
    """Verify explainable AI word indicators contain required fields for UI rendering."""
    result = trained_pipeline.predict("Exclusive crypto lottery payout of millions!")
    indicators = result["top_indicators"]
    assert isinstance(indicators, list)
    if indicators:
        item = indicators[0]
        assert "word" in item
        assert "inclination" in item
        assert item["inclination"] in ["spam", "ham"]
        assert "score" in item
        assert "tfidf_weight" in item
        assert item["score"] >= 0


def test_evaluation_contract_keys(trained_pipeline):
    """Verify evaluation dictionary contains all KPI and confusion matrix fields."""
    ev = trained_pipeline.last_evaluation
    assert ev is not None

    required_kpis = ["total_samples", "accuracy", "precision", "recall", "f1_score", "breakdown", "confusion_matrix"]
    for kpi in required_kpis:
        assert kpi in ev, f"Missing KPI key: {kpi}"

    bd = ev["breakdown"]
    assert {"true_negative", "false_positive", "false_negative", "true_positive"} == set(bd.keys())


def test_dataset_summary_contract():
    """Verify dataset summary supplies metrics for sidebar telemetry."""
    df = load_data()
    summary = get_dataset_summary(df)

    expected_keys = {"total", "spam_count", "ham_count", "spam_ratio", "ham_ratio", "avg_words_spam", "avg_words_ham"}
    assert expected_keys.issubset(summary.keys())
    assert summary["total"] == summary["spam_count"] + summary["ham_count"]
