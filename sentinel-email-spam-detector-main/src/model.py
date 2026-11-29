"""Machine learning classification pipeline using TfidfVectorizer with Naive Bayes and Logistic Regression architectures."""

from pathlib import Path
import re
from typing import Dict, Any, List, Optional, Tuple, Union
import joblib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer, ENGLISH_STOP_WORDS
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)

# Cybersecurity-tuned stopwords: preserve negations, modals, and security-relevant trigger words
PRESERVED_STOP_WORDS = {
    "not", "no", "never", "none", "neither", "nor", "cannot",
    "must", "should", "without", "against", "urgent", "call", "now", "free",
}
CYBER_STOP_WORDS = sorted(list(ENGLISH_STOP_WORDS - PRESERVED_STOP_WORDS))

# Preprocessing regex patterns
URL_REGEX = re.compile(r'https?://[^\s<>"]+|www\.[^\s<>"]+', re.IGNORECASE)
EMAIL_REGEX = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
PHONE_REGEX = re.compile(r'\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b')
CURRENCY_REGEX = re.compile(
    r'[\$€£¥]\s*\d+(?:,\d{3})*(?:\.\d+)?|\b\d+(?:,\d{3})*(?:\.\d+)?\s*(?:usd|eur|btc|eth|dollars|cents)\b',
    re.IGNORECASE,
)
PERCENT_REGEX = re.compile(r'\b\d+(?:\.\d+)?%')
EXCLAMATION_REGEX = re.compile(r'!{2,}')


def preprocess_email_text(text: str) -> str:
    """Apply cybersecurity domain-aware normalization before tokenization.

    Normalizes URLs (extracting TLD and path keywords), emails, phone numbers,
    currency amounts, percentages, and captures uppercase shouting and exclamation
    bursts while preserving negations and semantic cues.
    """
    if not text:
        return ""

    s = str(text)

    # Detect uppercase shouting (e.g., URGENT, FINAL NOTICE) before lowercasing
    caps_words = [w for w in s.split() if w.isupper() and len(w) >= 3 and w.isalpha()]
    caps_marker = " __ALL_CAPS__" if len(caps_words) >= 2 else ""

    # Detect excessive exclamation
    has_exclamation = " __EXCLAMATION_BURST__" if EXCLAMATION_REGEX.search(s) else ""

    # Normalize URLs while extracting TLD and path keywords
    def url_sub(match):
        url = match.group(0)
        tokens = ["__URL__"]
        lower_url = url.lower()
        if re.search(r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}', url):
            tokens.append("__URL_IP__")
        for tld in [".biz", ".ru", ".xyz", ".top", ".info", ".co", ".net", ".org", ".cn", ".tk"]:
            if tld in lower_url:
                tokens.append(f"__TLD_{tld.replace('.', '').upper()}__")
        words = re.findall(r'[a-zA-Z]{3,}', url)
        tokens.extend(words)
        return " " + " ".join(tokens) + " "

    s = URL_REGEX.sub(url_sub, s)
    s = EMAIL_REGEX.sub(" __EMAIL_ADDR__ ", s)
    s = PHONE_REGEX.sub(" __PHONE_NUM__ ", s)
    s = CURRENCY_REGEX.sub(" __CURRENCY_AMOUNT__ ", s)
    s = PERCENT_REGEX.sub(" __PERCENTAGE__ ", s)

    return (s + caps_marker + has_exclamation).strip()


class SpamClassifier:
    """End-to-end Spam Detection pipeline utilizing TF-IDF with Naive Bayes or Logistic Regression."""

    def __init__(
        self,
        classifier_type: str = "multinomial_nb",
        max_features: int = 3000,
        ngram_range: Tuple[int, int] = (1, 2),
        stop_words: Optional[Union[str, List[str]]] = "english",
        alpha: float = 1.0,
        C: float = 2.0,
        threshold: float = 0.50,
        sublinear_tf: bool = True,
    ):
        """Initialize the TF-IDF + Classifier pipeline.

        Args:
            classifier_type: Underlying classifier architecture ('multinomial_nb' or 'logistic_regression').
            max_features: Maximum vocabulary size for TF-IDF.
            ngram_range: (min_n, max_n) n-grams to extract.
            stop_words: Stop word removal ('english', list of words, or None).
            alpha: Laplace smoothing parameter for MultinomialNB.
            C: Inverse regularization strength for LogisticRegression.
            threshold: Probability decision threshold for spam (default 0.50, supports 0.60, etc.).
            sublinear_tf: Apply sublinear scaling (1 + log(tf)).
        """
        self.classifier_type = str(classifier_type).lower()
        self.max_features = max_features
        self.ngram_range = ngram_range
        self.stop_words = stop_words
        self.alpha = alpha
        self.C = C
        self.threshold = threshold
        self.sublinear_tf = sublinear_tf

        effective_stop_words = CYBER_STOP_WORDS if self.stop_words == "english" else self.stop_words

        if self.classifier_type in ("logistic_regression", "lr"):
            clf_step = LogisticRegression(C=self.C, max_iter=1000, random_state=42)
        else:
            clf_step = MultinomialNB(alpha=self.alpha)

        self.pipeline: Pipeline = Pipeline(
            [
                (
                    "tfidf",
                    TfidfVectorizer(
                        preprocessor=preprocess_email_text,
                        max_features=self.max_features,
                        ngram_range=self.ngram_range,
                        stop_words=effective_stop_words,
                        sublinear_tf=self.sublinear_tf,
                        token_pattern=r'(?u)\b\w+\b',
                        lowercase=True,
                    ),
                ),
                (
                    "classifier",
                    clf_step,
                ),
            ]
        )

        self.is_fitted: bool = False
        self.classes_: Optional[np.ndarray] = None
        self.last_evaluation: Optional[Dict[str, Any]] = None

    def train(self, X_train: Union[pd.Series, List[str]], y_train: Union[pd.Series, List[str]]) -> "SpamClassifier":
        """Train the TF-IDF vectorizer and classifier on training data.

        Args:
            X_train: Training email texts.
            y_train: Training labels ('spam' or 'ham').

        Returns:
            self
        """
        if len(X_train) == 0 or len(y_train) == 0:
            raise ValueError("Training data cannot be empty.")

        self.pipeline.fit(X_train, y_train)
        self.is_fitted = True
        self.classes_ = self.pipeline.named_steps["classifier"].classes_
        return self

    def evaluate(
        self,
        X_test: Union[pd.Series, List[str]],
        y_test: Union[pd.Series, List[str]],
    ) -> Dict[str, Any]:
        """Compute evaluation metrics on a test set: Precision, Recall, F1, and Confusion Matrix.

        Args:
            X_test: Evaluation email texts.
            y_test: Ground truth labels ('spam' or 'ham').

        Returns:
            Dictionary with computed metrics and confusion matrix breakdown.
        """
        if not self.is_fitted:
            raise RuntimeError("Model must be trained before evaluation.")

        if len(X_test) == 0 or len(y_test) == 0:
            raise ValueError("Evaluation data cannot be empty.")

        y_test_arr = np.array(y_test)

        raw_classes = list(self.pipeline.named_steps["classifier"].classes_)
        if set(raw_classes) == {0, 1}:
            class_map = {0: "ham", 1: "spam"}
            spam_col = raw_classes.index(1)
        else:
            class_map = {c: str(c) for c in raw_classes}
            spam_col = raw_classes.index("spam") if "spam" in raw_classes else 1

        if self.threshold != 0.50:
            probs = self.pipeline.predict_proba(X_test)
            y_pred = np.where(probs[:, spam_col] >= self.threshold, "spam", "ham")
        else:
            raw_pred = self.pipeline.predict(X_test)
            y_pred = np.array([class_map.get(p, str(p)) for p in raw_pred])

        # Basic scalar metrics with pos_label='spam'
        acc = float(accuracy_score(y_test_arr, y_pred))
        prec = float(precision_score(y_test_arr, y_pred, pos_label="spam", zero_division=0))
        rec = float(recall_score(y_test_arr, y_pred, pos_label="spam", zero_division=0))
        f1 = float(f1_score(y_test_arr, y_pred, pos_label="spam", zero_division=0))

        # Confusion Matrix with labels ordered as ['ham', 'spam']
        cm = confusion_matrix(y_test_arr, y_pred, labels=["ham", "spam"])
        tn, fp, fn, tp = int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1])

        # Per-class metrics
        prec_ham = float(precision_score(y_test_arr, y_pred, pos_label="ham", zero_division=0))
        rec_ham = float(recall_score(y_test_arr, y_pred, pos_label="ham", zero_division=0))
        f1_ham = float(f1_score(y_test_arr, y_pred, pos_label="ham", zero_division=0))

        report = classification_report(
            y_test_arr,
            y_pred,
            labels=["ham", "spam"],
            output_dict=True,
            zero_division=0,
        )

        results = {
            "total_samples": len(y_test_arr),
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),  # Spam precision
            "recall": round(rec, 4),        # Spam recall
            "f1_score": round(f1, 4),       # Spam F1 score
            "confusion_matrix": cm.tolist(),  # [[TN, FP], [FN, TP]]
            "breakdown": {
                "true_negative": tn,  # Ham correctly identified as Ham
                "false_positive": fp, # Ham mistakenly flagged as Spam (Type I error)
                "false_negative": fn, # Spam missed, allowed as Ham (Type II error)
                "true_positive": tp,  # Spam correctly identified as Spam
            },
            "per_class": {
                "ham": {
                    "precision": round(prec_ham, 4),
                    "recall": round(rec_ham, 4),
                    "f1": round(f1_ham, 4),
                    "support": int((y_test_arr == "ham").sum()),
                },
                "spam": {
                    "precision": round(prec, 4),
                    "recall": round(rec, 4),
                    "f1": round(f1, 4),
                    "support": int((y_test_arr == "spam").sum()),
                },
            },
            "classification_report": report,
        }

        self.last_evaluation = results
        return results

    def predict(self, text: str) -> Dict[str, Any]:
        """Predict whether an email text is spam or ham with probabilities and explainable indicators.

        Args:
            text: Email text content to classify.

        Returns:
            Dictionary containing prediction label, confidence, probabilities, and top words.
        """
        if not self.is_fitted:
            raise RuntimeError("Model must be trained before predicting.")

        clean_text = str(text or "").strip()
        if not clean_text:
            # Handle empty input gracefully
            return {
                "label": "ham",
                "confidence": 0.5,
                "probabilities": {"ham": 0.5, "spam": 0.5},
                "top_indicators": [],
                "is_empty": True,
            }

        # Predict probabilities
        probs = self.pipeline.predict_proba([clean_text])[0]
        raw_classes = list(self.pipeline.named_steps["classifier"].classes_)

        if set(raw_classes) == {0, 1}:
            class_map = {0: "ham", 1: "spam"}
        else:
            class_map = {c: str(c) for c in raw_classes}

        prob_dict = {class_map[c]: float(probs[i]) for i, c in enumerate(raw_classes)}
        prob_spam = float(prob_dict.get("spam", 0.0))
        prob_ham = float(prob_dict.get("ham", 0.0))

        if self.threshold != 0.50:
            is_spam = prob_spam >= self.threshold
            predicted_class = "spam" if is_spam else "ham"
            confidence = prob_spam if is_spam else prob_ham
        else:
            predicted_class = max(prob_dict, key=prob_dict.get)
            confidence = float(prob_dict[predicted_class])

        # Extract top indicator words using directional feature attribution
        top_indicators = self._explain_prediction(clean_text)

        return {
            "label": predicted_class,
            "confidence": round(confidence, 4),
            "probabilities": {
                "ham": round(prob_ham, 4),
                "spam": round(prob_spam, 4),
            },
            "top_indicators": top_indicators,
            "is_empty": False,
        }

    def _explain_prediction(self, text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Identify key words in the input text that swayed the classification."""
        try:
            tfidf = self.pipeline.named_steps["tfidf"]
            classifier = self.pipeline.named_steps["classifier"]
            classes = list(classifier.classes_)
            is_binary_int = set(classes) == {0, 1}
            if not is_binary_int and ("spam" not in classes or "ham" not in classes):
                return []

            # Transform input email
            vec = tfidf.transform([text])
            feature_names = tfidf.get_feature_names_out()

            # Find active tokens in vocabulary
            coo = vec.tocoo()
            if coo.nnz == 0:
                return []

            indicators = []
            if hasattr(classifier, "coef_"):
                # Logistic Regression feature attribution: w_j * x_j
                coefs = classifier.coef_[0]
                for col_idx, tfidf_weight in zip(coo.col, coo.data):
                    word = feature_names[col_idx]
                    weight = float(coefs[col_idx])
                    raw_contrib = weight * float(tfidf_weight)
                    inclination = "spam" if raw_contrib > 0 else "ham"
                    indicators.append({
                        "word": word,
                        "inclination": inclination,
                        "score": round(float(abs(raw_contrib)), 4),
                        "tfidf_weight": round(float(tfidf_weight), 4),
                    })
            elif hasattr(classifier, "feature_log_prob_"):
                # Multinomial Naive Bayes log ratio feature attribution
                spam_idx = classes.index(1) if 1 in classes else classes.index("spam")
                ham_idx = classes.index(0) if 0 in classes else classes.index("ham")
                log_prob = classifier.feature_log_prob_
                for col_idx, tfidf_weight in zip(coo.col, coo.data):
                    word = feature_names[col_idx]
                    spam_weight = log_prob[spam_idx, col_idx]
                    ham_weight = log_prob[ham_idx, col_idx]
                    diff = (spam_weight - ham_weight) * tfidf_weight
                    inclination = "spam" if diff > 0 else "ham"
                    indicators.append({
                        "word": word,
                        "inclination": inclination,
                        "score": round(float(abs(diff)), 4),
                        "tfidf_weight": round(float(tfidf_weight), 4),
                    })

            # Sort by absolute impact
            indicators.sort(key=lambda x: x["score"], reverse=True)
            return indicators[:top_k]
        except Exception:
            return []

    def save(self, filepath: Union[str, Path]) -> None:
        """Persist the trained classifier pipeline to disk."""
        if not self.is_fitted:
            raise RuntimeError("Cannot save an unfitted model.")
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, path)

    @classmethod
    def load(cls, filepath: Union[str, Path], threshold: float = 0.50) -> "SpamClassifier":
        """Load a saved SpamClassifier pipeline from disk and validate compatibility."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Saved model file not found at {path}")
        loaded = joblib.load(path)

        if isinstance(loaded, Pipeline):
            steps = dict(loaded.steps)
            if "tfidf" not in steps or "classifier" not in steps:
                raise ValueError(f"Incompatible model pipeline architecture at {path}. Expected 'tfidf' and 'classifier' steps.")
            clf = steps["classifier"]
            clf_type = "logistic_regression" if isinstance(clf, LogisticRegression) else "multinomial_nb"
            model = cls(classifier_type=clf_type, threshold=threshold)
            model.pipeline = loaded
            model.is_fitted = True
            model.classes_ = clf.classes_
            return model
        elif isinstance(loaded, cls):
            if not hasattr(loaded, "pipeline") or not hasattr(loaded, "is_fitted"):
                raise ValueError(f"Incompatible model format loaded from {path}. Missing required pipeline attributes.")
            if not loaded.is_fitted:
                raise ValueError(f"Loaded model from {path} is not fitted.")
            steps = dict(loaded.pipeline.steps)
            if "tfidf" not in steps or "classifier" not in steps:
                raise ValueError(f"Incompatible model pipeline architecture at {path}. Expected 'tfidf' and 'classifier' steps.")
            loaded.threshold = threshold
            return loaded
        else:
            raise ValueError(f"Incompatible model format loaded from {path}. Unexpected object type {type(loaded)}.")
