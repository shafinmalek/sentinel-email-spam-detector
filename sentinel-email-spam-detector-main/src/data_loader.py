"""Data loading, normalization, and validation utilities for email datasets."""

from pathlib import Path
from typing import Tuple, Union, BinaryIO, Optional, Dict, Any
import pandas as pd
from sklearn.model_selection import train_test_split

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_emails.csv"


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize common email spam dataset column names to 'label' and 'text'.

    Supports common formats:
    - ('label', 'text')
    - ('target', 'text')
    - ('Category', 'Message')
    - ('v1', 'v2')  [standard Kaggle SMS/email spam collection format]
    - ('class', 'email')
    """
    df = df.copy()
    col_map = {}
    lower_cols = {col.lower(): col for col in df.columns}

    # Detect label column
    label_candidates = ["label", "target", "category", "v1", "class", "spam"]
    text_candidates = ["text", "message", "email", "content", "body", "v2", "sms"]

    found_label = None
    for cand in label_candidates:
        if cand in lower_cols:
            found_label = lower_cols[cand]
            break

    found_text = None
    for cand in text_candidates:
        if cand in lower_cols and lower_cols[cand] != found_label:
            found_text = lower_cols[cand]
            break

    if not found_label or not found_text:
        # Fallback: if 2 columns, assume first is label, second is text
        if len(df.columns) >= 2:
            found_label = df.columns[0]
            found_text = df.columns[1]
        else:
            raise ValueError(
                f"CSV must contain at least a label and text column. Found columns: {list(df.columns)}"
            )

    col_map[found_label] = "label"
    col_map[found_text] = "text"
    df = df.rename(columns=col_map)
    return df[["label", "text"]]


def normalize_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize label values to lowercase 'spam' or 'ham'."""
    df = df.copy()

    def map_val(val: Any) -> str:
        if pd.isna(val):
            return ""
        s = str(val).strip().lower()
        if s in ["1", "spam", "true", "yes", "s"]:
            return "spam"
        if s in ["0", "ham", "legit", "false", "no", "h"]:
            return "ham"
        return s

    df["label"] = df["label"].apply(map_val)
    # Drop rows that do not map to spam or ham
    valid_mask = df["label"].isin(["spam", "ham"])
    df = df[valid_mask]
    return df


def load_data(
    source: Optional[Union[str, Path, BinaryIO]] = None,
) -> pd.DataFrame:
    """Load and normalize email dataset from filepath, buffer, or fallback sample.

    Args:
        source: Optional file path or uploaded file buffer. If None, uses fallback dataset.

    Returns:
        pd.DataFrame with 'label' and 'text' columns.
    """
    if source is None:
        if not DEFAULT_DATA_PATH.exists():
            raise FileNotFoundError(f"Default sample dataset not found at {DEFAULT_DATA_PATH}")
        df = pd.read_csv(DEFAULT_DATA_PATH)
    elif isinstance(source, (str, Path)):
        p = Path(source)
        if not p.exists():
            raise FileNotFoundError(f"Dataset file not found at {p}")
        df = pd.read_csv(p)
    else:
        # File-like buffer (e.g. from Streamlit file uploader)
        df = pd.read_csv(source)

    df = normalize_columns(df)
    df = normalize_labels(df)

    # Clean text: ensure string, strip whitespace, drop empties
    df["text"] = df["text"].astype(str).str.strip()
    df = df[df["text"].str.len() > 0]
    df = df.reset_index(drop=True)

    if df.empty:
        raise ValueError("Dataset contains no valid spam/ham rows after cleaning.")

    return df


def split_data(
    df: pd.DataFrame,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.Series, pd.Series, pd.Series, pd.Series]:
    """Perform a stratified train/test split on the dataset.

    Args:
        df: DataFrame containing 'label' and 'text'
        test_size: Proportion of dataset to include in test split (default 0.2)
        random_state: Random state for reproducibility

    Returns:
        X_train, X_test, y_train, y_test
    """
    if "label" not in df.columns or "text" not in df.columns:
        raise ValueError("DataFrame must contain 'label' and 'text' columns.")

    class_counts = df["label"].value_counts()
    if len(class_counts) < 2:
        raise ValueError("Dataset must contain at least 2 classes ('spam' and 'ham') to split.")

    # Stratified split requires at least 2 samples per class in test set
    min_count = class_counts.min()
    can_stratify = (min_count >= 2) and (min_count * test_size >= 1)

    X = df["text"]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=random_state,
        stratify=y if can_stratify else None,
    )

    return X_train, X_test, y_train, y_test


def get_dataset_summary(df: pd.DataFrame) -> Dict[str, Any]:
    """Compute summary statistics for a dataset."""
    total = len(df)
    counts = df["label"].value_counts().to_dict()
    spam_count = counts.get("spam", 0)
    ham_count = counts.get("ham", 0)

    # Compute word length stats
    df_copy = df.copy()
    df_copy["word_count"] = df_copy["text"].apply(lambda t: len(t.split()))

    avg_words_spam = float(df_copy[df_copy["label"] == "spam"]["word_count"].mean()) if spam_count else 0.0
    avg_words_ham = float(df_copy[df_copy["label"] == "ham"]["word_count"].mean()) if ham_count else 0.0

    return {
        "total": total,
        "spam_count": spam_count,
        "ham_count": ham_count,
        "spam_ratio": (spam_count / total) if total > 0 else 0.0,
        "ham_ratio": (ham_count / total) if total > 0 else 0.0,
        "avg_words_spam": round(avg_words_spam, 1),
        "avg_words_ham": round(avg_words_ham, 1),
    }
