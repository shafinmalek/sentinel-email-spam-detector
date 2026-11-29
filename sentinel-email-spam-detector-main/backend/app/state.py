"""State management for the SENTINEL threat intelligence backend.

Maintains the active SpamClassifier pipeline, training data, evaluation metrics,
and provides thread-safe access for inference, threshold management, and retraining.
"""

import datetime
import io
import json
import logging
import os
from pathlib import Path
import sys
import threading
from typing import Dict, Any, Tuple, Optional
import pandas as pd

# Configure logger
logger = logging.getLogger("sentinel.state")

# Ensure project root is in sys.path so src.* modules can be imported
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_loader import (
    load_data,
    split_data,
    get_dataset_summary,
    DEFAULT_DATA_PATH,
)
from src.model import SpamClassifier

# Primary production artifact path & persistent config
PRODUCTION_MODEL_PATH = PROJECT_ROOT / "artifacts" / "production_model.joblib"
THRESHOLD_CONFIG_PATH = PROJECT_ROOT / "artifacts" / "threshold_config.json"
DEFAULT_SPAM_THRESHOLD = float(os.getenv("SENTINEL_SPAM_THRESHOLD", "0.50"))


def is_demo_mode() -> bool:
    """Check if the application is running in ephemeral demo mode (e.g. Render Free tier)."""
    return os.getenv("DEMO_MODE", "false").lower() in ("true", "1", "yes")


class PipelineState:
    """Singleton holding the live machine learning pipeline and active corpus."""

    def __init__(self):
        self._lock = threading.RLock()
        self.df: Optional[pd.DataFrame] = None
        self.classifier: Optional[SpamClassifier] = None
        self.eval_results: Optional[Dict[str, Any]] = None
        self.corpus_source: str = "Stage B.2 Production Corpus (Unified Public & Curated)"
        self.test_size: float = 0.20
        self.alpha: float = 1.0
        self.ngram_max: int = 2
        self.max_features: int = 3000
        self.random_state: int = 42
        self.train_count: int = 0
        self.test_count: int = 0
        self.threshold: float = DEFAULT_SPAM_THRESHOLD
        self.engine_name: str = "TF-IDF + Logistic Regression (C=2.0) [Production] [Fallback: Naive Bayes]"

    def initialize(self) -> None:
        """Initialize the pipeline by loading the production model artifact, or falling back to baseline."""
        if self.df is None or self.classifier is None:
            with self._lock:
                if self.df is None or self.classifier is None:
                    # Check for persisted threshold configuration
                    if THRESHOLD_CONFIG_PATH.exists():
                        try:
                            with open(THRESHOLD_CONFIG_PATH, "r", encoding="utf-8") as f:
                                saved_cfg = json.load(f)
                                if "threshold" in saved_cfg and 0.0 < float(saved_cfg["threshold"]) < 1.0:
                                    self.threshold = float(saved_cfg["threshold"])
                                    logger.info("Loaded persisted decision threshold: %.2f", self.threshold)
                        except Exception as ex:
                            logger.warning("Could not read persisted threshold config: %s", ex)

                    self.df = load_data(DEFAULT_DATA_PATH)

                    # Attempt to load verified production artifact
                    if PRODUCTION_MODEL_PATH.exists():
                        try:
                            logger.info("Loading production model artifact from %s", PRODUCTION_MODEL_PATH)
                            prod_clf = SpamClassifier.load(PRODUCTION_MODEL_PATH, threshold=self.threshold)
                            X_train, X_test, y_train, y_test = split_data(
                                self.df, test_size=self.test_size, random_state=self.random_state
                            )
                            self.train_count = len(X_train)
                            self.test_count = len(X_test)
                            eval_results = prod_clf.evaluate(X_test, y_test)

                            self.classifier = prod_clf
                            self.eval_results = eval_results
                            self.corpus_source = "Stage B.2 Production Corpus (Unified Public & Curated)"
                            self.engine_name = "TF-IDF + Logistic Regression (C=2.0) [Production] [Fallback: Naive Bayes]"
                            logger.info("Production model successfully loaded and verified.")
                            return
                        except Exception as ex:
                            logger.error(
                                "Failed to load production artifact from %s: %s. Falling back to baseline training.",
                                PRODUCTION_MODEL_PATH,
                                ex,
                            )
                    else:
                        logger.warning(
                            "Production model artifact %s not found. Falling back to baseline training.",
                            PRODUCTION_MODEL_PATH,
                        )

                    # Fallback to baseline model
                    self.engine_name = "TF-IDF + Multinomial Naive Bayes [Baseline]"
                    self.corpus_source = "Curated Baseline (80 Labeled Emails)"
                    self._train_and_evaluate()

    def _train_and_evaluate(self) -> None:
        """Internal helper to train the classifier and compute evaluation metrics."""
        with self._lock:
            X_train, X_test, y_train, y_test = split_data(
                self.df, test_size=self.test_size, random_state=self.random_state
            )
            train_count = len(X_train)
            test_count = len(X_test)

            new_classifier = SpamClassifier(
                alpha=self.alpha,
                ngram_range=(1, self.ngram_max),
                max_features=self.max_features,
                threshold=self.threshold,
            )
            new_classifier.train(X_train, y_train)
            eval_results = new_classifier.evaluate(X_test, y_test)

            # Atomic assignment ensures in-flight requests never observe an unfitted model
            self.train_count = train_count
            self.test_count = test_count
            self.classifier = new_classifier
            self.eval_results = eval_results

    def set_threshold(self, new_threshold: float) -> float:
        """Update decision threshold dynamically and persist safely."""
        if not (0.0 < new_threshold < 1.0):
            raise ValueError("Threshold must be strictly between 0.0 and 1.0")
        with self._lock:
            self.threshold = float(new_threshold)
            if self.classifier is not None:
                self.classifier.threshold = self.threshold
            # Persist configuration to disk
            try:
                THRESHOLD_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
                with open(THRESHOLD_CONFIG_PATH, "w", encoding="utf-8") as f:
                    json.dump(
                        {
                            "threshold": self.threshold,
                            "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                        },
                        f,
                        indent=2,
                    )
                logger.info("Persisted spam decision threshold %.2f to %s", self.threshold, THRESHOLD_CONFIG_PATH)
            except (OSError, IOError) as ex:
                logger.error("Failed to persist decision threshold to disk at %s: %s", THRESHOLD_CONFIG_PATH, ex)
                raise RuntimeError(
                    f"Storage persistence failure: Unable to write threshold configuration to disk ({ex}). "
                    "Ensure artifacts/ volume is mounted and writable."
                ) from ex

            return self.threshold

    def predict(self, text: str) -> Dict[str, Any]:
        """Perform inference on input text."""
        self.initialize()
        with self._lock:
            clf = self.classifier
        return clf.predict(text)

    def evaluate(self) -> Dict[str, Any]:
        """Return the current evaluation metrics on the held-out test split."""
        self.initialize()
        with self._lock:
            return self.eval_results

    def get_summary(self) -> Dict[str, Any]:
        """Get dataset summary statistics."""
        self.initialize()
        with self._lock:
            summary = get_dataset_summary(self.df)
            summary["source"] = self.corpus_source
            return summary

    def get_records(
        self,
        search: Optional[str] = None,
        label: Optional[str] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> Dict[str, Any]:
        """Filter, search, and paginate dataset records."""
        self.initialize()
        df_filtered = self.df.copy()

        if label and label.lower() != "all":
            df_filtered = df_filtered[df_filtered["label"] == label.lower()]

        if search and search.strip():
            df_filtered = df_filtered[
                df_filtered["text"].str.contains(search.strip(), case=False, na=False)
            ]

        total = len(df_filtered)
        start = (page - 1) * page_size
        end = start + page_size

        subset = df_filtered.iloc[start:end]
        records = [
            {"id": int(idx), "label": row["label"], "text": row["text"]}
            for idx, row in subset.iterrows()
        ]

        return {
            "total": total,
            "page": page,
            "page_size": page_size,
            "records": records,
        }

    def retrain(
        self,
        test_size: float = 0.20,
        alpha: float = 1.0,
        ngram_max: int = 2,
        max_features: int = 3000,
    ) -> Dict[str, Any]:
        """Update hyperparameters and retrain pipeline."""
        self.initialize()
        with self._lock:
            self.test_size = test_size
            self.alpha = alpha
            self.ngram_max = ngram_max
            self.max_features = max_features
            self.corpus_source = "Custom Retrained Corpus"
            self.engine_name = "TF-IDF + Multinomial Naive Bayes [Retrained]"
            self._train_and_evaluate()
            return self.eval_results

    def upload_dataset(self, file_bytes: bytes, filename: str) -> Dict[str, Any]:
        """Load a new uploaded CSV, validate, and retrain."""
        buffer = io.BytesIO(file_bytes)
        new_df = load_data(buffer)
        with self._lock:
            self.df = new_df
            self.corpus_source = f"Uploaded File: {filename}"
            self._train_and_evaluate()
            return self.get_summary()

    def reset_dataset(self) -> Dict[str, Any]:
        """Reset dataset to baseline sample_emails.csv."""
        with self._lock:
            self.df = load_data(DEFAULT_DATA_PATH)
            self.corpus_source = "Curated Baseline (80 Labeled Emails)"
            self.engine_name = "TF-IDF + Multinomial Naive Bayes [Baseline]"
            self._train_and_evaluate()
            return self.get_summary()


# Global singleton instance
pipeline_state = PipelineState()
