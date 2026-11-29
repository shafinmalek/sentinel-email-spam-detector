"""Unit tests for data loading and preprocessing module."""

import io
import pytest
import pandas as pd
from src.data_loader import (
    load_data,
    normalize_columns,
    normalize_labels,
    split_data,
    get_dataset_summary,
    DEFAULT_DATA_PATH,
)


def test_default_sample_dataset_exists():
    """Verify that the sample dataset file exists on disk."""
    assert DEFAULT_DATA_PATH.exists(), f"Sample dataset missing at {DEFAULT_DATA_PATH}"


def test_load_default_sample_dataset():
    """Verify load_data with no arguments loads and cleans the sample dataset."""
    df = load_data()
    assert isinstance(df, pd.DataFrame)
    assert not df.empty
    assert list(df.columns) == ["label", "text"]

    # Verify labels are strictly 'spam' or 'ham'
    unique_labels = set(df["label"].unique())
    assert unique_labels == {"spam", "ham"}

    # Verify both classes have substantial data
    counts = df["label"].value_counts()
    assert counts["spam"] >= 20
    assert counts["ham"] >= 20

    # Verify no nulls or empty strings
    assert df["text"].isna().sum() == 0
    assert (df["text"].str.strip() == "").sum() == 0


def test_normalize_columns_variants():
    """Verify handling of different common CSV column naming conventions."""
    # Kaggle SMS spam collection style (v1, v2)
    df_v = pd.DataFrame({"v1": ["spam", "ham"], "v2": ["win money", "hello there"]})
    norm_v = normalize_columns(df_v)
    assert list(norm_v.columns) == ["label", "text"]

    # Category / Message style
    df_cat = pd.DataFrame({"Category": ["ham"], "Message": ["see you soon"]})
    norm_cat = normalize_columns(df_cat)
    assert list(norm_cat.columns) == ["label", "text"]

    # Target / Email style
    df_tgt = pd.DataFrame({"target": ["1"], "email": ["urgent wire transfer"]})
    norm_tgt = normalize_columns(df_tgt)
    assert list(norm_tgt.columns) == ["label", "text"]


def test_normalize_labels_mapping():
    """Verify label standardization converts numeric and uppercase variations."""
    df = pd.DataFrame({
        "label": ["1", "0", "SPAM", "Ham", "legit", "invalid_label"],
        "text": ["t1", "t2", "t3", "t4", "t5", "t6"],
    })
    cleaned = normalize_labels(df)
    # invalid_label must be filtered out
    assert len(cleaned) == 5
    assert set(cleaned["label"].unique()) == {"spam", "ham"}
    assert cleaned.iloc[0]["label"] == "spam"
    assert cleaned.iloc[1]["label"] == "ham"


def test_split_data_proportions():
    """Verify stratified split produces expected shapes and maintains class balance."""
    df = load_data()
    X_train, X_test, y_train, y_test = split_data(df, test_size=0.25, random_state=42)

    total = len(df)
    assert len(X_train) + len(X_test) == total
    assert len(X_train) == len(y_train)
    assert len(X_test) == len(y_test)

    # Check both classes are present in both train and test
    assert "spam" in y_train.values and "ham" in y_train.values
    assert "spam" in y_test.values and "ham" in y_test.values


def test_split_data_invalid():
    """Verify split_data raises ValueError on invalid input."""
    # Missing columns
    with pytest.raises(ValueError, match="DataFrame must contain"):
        split_data(pd.DataFrame({"colA": [1, 2]}))

    # Single class only
    single_class_df = pd.DataFrame({"label": ["ham", "ham", "ham"], "text": ["a", "b", "c"]})
    with pytest.raises(ValueError, match="at least 2 classes"):
        split_data(single_class_df)


def test_get_dataset_summary():
    """Verify summary statistics calculations."""
    df = pd.DataFrame({
        "label": ["spam", "spam", "ham", "ham"],
        "text": ["win cash now", "click here fast", "hello friend", "see you tomorrow at lunch"],
    })
    summary = get_dataset_summary(df)
    assert summary["total"] == 4
    assert summary["spam_count"] == 2
    assert summary["ham_count"] == 2
    assert summary["spam_ratio"] == 0.5
    assert summary["ham_ratio"] == 0.5
    assert summary["avg_words_spam"] > 0
    assert summary["avg_words_ham"] > 0
