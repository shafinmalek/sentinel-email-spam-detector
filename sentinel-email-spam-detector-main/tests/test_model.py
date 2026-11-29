"""Unit tests for the SpamClassifier machine learning pipeline."""

import pytest
import numpy as np
from src.data_loader import load_data, split_data
from src.model import SpamClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB


@pytest.fixture
def sample_dataset():
    """Fixture providing train/test split from sample dataset."""
    df = load_data()
    return split_data(df, test_size=0.25, random_state=42)


@pytest.fixture
def trained_classifier(sample_dataset):
    """Fixture providing a trained SpamClassifier instance."""
    X_train, _, y_train, _ = sample_dataset
    classifier = SpamClassifier(alpha=1.0, max_features=2000)
    classifier.train(X_train, y_train)
    return classifier


def test_pipeline_architecture():
    """Verify that SpamClassifier utilizes TfidfVectorizer and MultinomialNB."""
    model = SpamClassifier()
    assert not model.is_fitted

    steps = dict(model.pipeline.steps)
    assert "tfidf" in steps, "Pipeline must contain 'tfidf' step"
    assert "classifier" in steps, "Pipeline must contain 'classifier' step"

    assert isinstance(steps["tfidf"], TfidfVectorizer)
    assert isinstance(steps["classifier"], MultinomialNB)


def test_model_training(sample_dataset):
    """Verify model fits cleanly and registers classes."""
    X_train, _, y_train, _ = sample_dataset
    model = SpamClassifier()
    model.train(X_train, y_train)

    assert model.is_fitted
    assert model.classes_ is not None
    assert set(model.classes_) == {"spam", "ham"}


def test_predict_before_train_raises_error():
    """Verify predicting on an unfitted model raises RuntimeError."""
    model = SpamClassifier()
    with pytest.raises(RuntimeError, match="must be trained"):
        model.predict("test email")


def test_evaluate_before_train_raises_error():
    """Verify evaluating an unfitted model raises RuntimeError."""
    model = SpamClassifier()
    with pytest.raises(RuntimeError, match="must be trained"):
        model.evaluate(["email 1"], ["ham"])


def test_model_evaluation_metrics(trained_classifier, sample_dataset):
    """Verify evaluation returns precision, recall, f1, and confusion matrix."""
    _, X_test, _, y_test = sample_dataset
    metrics = trained_classifier.evaluate(X_test, y_test)

    assert "accuracy" in metrics
    assert "precision" in metrics
    assert "recall" in metrics
    assert "f1_score" in metrics
    assert "confusion_matrix" in metrics
    assert "breakdown" in metrics

    # All metrics should be in valid probability range [0, 1]
    for key in ["accuracy", "precision", "recall", "f1_score"]:
        assert 0.0 <= metrics[key] <= 1.0

    # Verify confusion matrix structure: 2x2
    cm = metrics["confusion_matrix"]
    assert len(cm) == 2
    assert len(cm[0]) == 2
    assert len(cm[1]) == 2

    # Verify breakdown consistency
    bd = metrics["breakdown"]
    total_breakdown = bd["true_negative"] + bd["false_positive"] + bd["false_negative"] + bd["true_positive"]
    assert total_breakdown == len(X_test)


def test_predictions_spam_and_ham(trained_classifier):
    """Verify classifier correctly labels distinct spam and ham emails."""
    spam_sample = "URGENT: You've won $1,000,000 in international lottery. Deposit bitcoin to claim prize immediately!"
    ham_sample = "Hi team, please find attached the meeting minutes and project slide deck for tomorrow's sync."

    res_spam = trained_classifier.predict(spam_sample)
    assert res_spam["label"] == "spam"
    assert res_spam["confidence"] > 0.5
    assert res_spam["probabilities"]["spam"] > res_spam["probabilities"]["ham"]

    res_ham = trained_classifier.predict(ham_sample)
    assert res_ham["label"] == "ham"
    assert res_ham["confidence"] > 0.5
    assert res_ham["probabilities"]["ham"] > res_ham["probabilities"]["spam"]


def test_top_indicators_returned(trained_classifier):
    """Verify top informative words are returned with score and inclination."""
    email = "Congratulations! You won cash prize bonus today"
    res = trained_classifier.predict(email)
    indicators = res["top_indicators"]
    assert isinstance(indicators, list)
    if indicators:
        assert "word" in indicators[0]
        assert "inclination" in indicators[0]
        assert "score" in indicators[0]
        assert indicators[0]["inclination"] in ["spam", "ham"]


def test_edge_cases_empty_or_whitespace(trained_classifier):
    """Verify graceful handling of empty or blank text."""
    res_empty = trained_classifier.predict("")
    assert res_empty["label"] == "ham"
    assert res_empty["is_empty"] is True

    res_spaces = trained_classifier.predict("   \n\t  ")
    assert res_spaces["label"] == "ham"
    assert res_spaces["is_empty"] is True


def test_edge_case_unseen_vocabulary(trained_classifier):
    """Verify graceful prediction when none of the words exist in training vocabulary."""
    res = trained_classifier.predict("xyzabc98765 qwerty1234444 zzzzzzz")
    assert res["label"] in ["spam", "ham"]
    assert 0.0 <= res["confidence"] <= 1.0


def test_model_serialization(trained_classifier, tmp_path):
    """Verify saving and loading model produces consistent predictions."""
    save_file = tmp_path / "model.joblib"
    trained_classifier.save(save_file)

    loaded = SpamClassifier.load(save_file)
    assert loaded.is_fitted
    assert list(loaded.classes_) == list(trained_classifier.classes_)

    test_text = "Important budget review meeting tomorrow"
    p1 = trained_classifier.predict(test_text)
    p2 = loaded.predict(test_text)
    assert p1["label"] == p2["label"]
    assert p1["confidence"] == p2["confidence"]
