"""Model evaluation and metrics endpoint."""

import logging
from fastapi import APIRouter, HTTPException
from backend.app.schemas import EvaluateResponse
from backend.app.state import pipeline_state

logger = logging.getLogger("sentinel.analytics")
router = APIRouter(tags=["Analytics"])


@router.get("/evaluate", response_model=EvaluateResponse)
def get_evaluation_metrics():
    """Return scikit-learn evaluation metrics computed on the held-out test split."""
    try:
        metrics = pipeline_state.evaluate()
        return metrics
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to calculate evaluation metrics.")
        raise HTTPException(
            status_code=500,
            detail="Failed to calculate evaluation metrics.",
        )
