"""Prediction endpoint for email threat classification."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas import PredictRequest, PredictResponse
from backend.app.state import pipeline_state
from backend.app.rate_limiter import limiter_predict

logger = logging.getLogger("sentinel.predict")
router = APIRouter(tags=["Inference"])


@router.post("/predict", response_model=PredictResponse, dependencies=[Depends(limiter_predict)])
def predict_email(payload: PredictRequest):
    """Classify an email as Spam or Ham and return probability distributions and explainable AI tokens."""
    try:
        clean_text = payload.text.strip()
        if not clean_text:
            return PredictResponse(
                label="ham",
                confidence=0.5,
                probabilities={"ham": 0.5, "spam": 0.5},
                top_indicators=[],
                is_empty=True,
            )

        result = pipeline_state.predict(clean_text)
        return PredictResponse(
            label=result["label"],
            confidence=result["confidence"],
            probabilities=result["probabilities"],
            top_indicators=result["top_indicators"],
            is_empty=result["is_empty"],
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("An unhandled exception occurred during threat inference.")
        raise HTTPException(
            status_code=500,
            detail="An error occurred during threat inference.",
        )
