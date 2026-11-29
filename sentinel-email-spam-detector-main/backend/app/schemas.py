"""Pydantic data validation schemas for SENTINEL API."""

from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class Indicator(BaseModel):
    """Token attribution explaining directional influence."""
    word: str
    inclination: str = Field(..., description="'spam' or 'ham'")
    score: float
    tfidf_weight: float


class PredictRequest(BaseModel):
    """Payload for email threat prediction."""
    text: str = Field(..., min_length=1, max_length=50000, description="Raw email text to analyze")


class PredictResponse(BaseModel):
    """Result of email threat classification."""
    label: str = Field(..., description="'spam' or 'ham'")
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: Dict[str, float]
    top_indicators: List[Indicator]
    is_empty: bool = False


class ConfusionMatrixBreakdown(BaseModel):
    """Categorized confusion matrix counts."""
    true_negative: int
    false_positive: int
    false_negative: int
    true_positive: int


class ClassMetric(BaseModel):
    """Individual class precision, recall, and support."""
    precision: float
    recall: float
    f1: float
    support: int


class EvaluateResponse(BaseModel):
    """Model evaluation metrics on held-out test data."""
    total_samples: int
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    breakdown: ConfusionMatrixBreakdown
    confusion_matrix: List[List[int]]
    per_class: Dict[str, ClassMetric]
    classification_report: Dict[str, Any]


class DatasetSummaryResponse(BaseModel):
    """Dataset summary statistics."""
    source: str
    total: int
    spam_count: int
    ham_count: int
    spam_ratio: float
    ham_ratio: float
    avg_words_spam: float
    avg_words_ham: float


class EmailRecord(BaseModel):
    """Individual labeled email item."""
    id: int
    label: str
    text: str


class RecordsResponse(BaseModel):
    """Paginated list of dataset records."""
    total: int
    page: int
    page_size: int
    records: List[EmailRecord]


class RetrainRequest(BaseModel):
    """Hyperparameters for retraining pipeline."""
    test_size: float = Field(0.20, ge=0.10, le=0.40, description="Test split proportion")
    alpha: float = Field(1.0, ge=0.01, le=5.0, description="Laplace smoothing alpha")
    ngram_max: int = Field(2, ge=1, le=3, description="Maximum n-gram length (1=unigrams, 2=bigrams)")
    max_features: int = Field(3000, ge=500, le=10000, description="Max vocabulary features")


class StatusResponse(BaseModel):
    """Service and model pipeline status."""
    status: str
    engine: str
    model_fitted: bool
    corpus_source: str
    total_records: int
    test_split_ratio: float
    alpha: float
    ngram_range: List[int]


class ThresholdRequest(BaseModel):
    """Payload to update spam classification threshold."""
    threshold: float = Field(..., gt=0.0, lt=1.0, description="Decision threshold between 0.0 and 1.0")


class ThresholdResponse(BaseModel):
    """Spam classification threshold response."""
    threshold: float
    status: str = "success"
