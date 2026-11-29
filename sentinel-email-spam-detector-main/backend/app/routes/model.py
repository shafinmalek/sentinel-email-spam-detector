"""Model configuration, status, and retraining endpoints."""

import logging
from fastapi import APIRouter, HTTPException, Depends
from backend.app.schemas import (
    RetrainRequest,
    EvaluateResponse,
    StatusResponse,
    ThresholdRequest,
    ThresholdResponse,
)
from backend.app.state import pipeline_state, is_demo_mode
from backend.app.auth import require_admin
from backend.app.rate_limiter import limiter_threshold, limiter_retrain

logger = logging.getLogger("sentinel.model_route")
router = APIRouter(tags=["Model Management"])


@router.get("/model/status", response_model=StatusResponse)
def get_model_status():
    """Retrieve operational status and active hyperparameters of the pipeline."""
    pipeline_state.initialize()
    return StatusResponse(
        status="active",
        engine=pipeline_state.engine_name,
        model_fitted=pipeline_state.classifier.is_fitted if pipeline_state.classifier else False,
        corpus_source=pipeline_state.corpus_source,
        total_records=len(pipeline_state.df) if pipeline_state.df is not None else 0,
        test_split_ratio=pipeline_state.test_size,
        alpha=pipeline_state.alpha,
        ngram_range=[1, pipeline_state.ngram_max],
    )


@router.get("/model/threshold", response_model=ThresholdResponse)
def get_model_threshold():
    """Retrieve the current spam decision threshold."""
    pipeline_state.initialize()
    return ThresholdResponse(threshold=pipeline_state.threshold)


@router.post(
    "/model/threshold",
    response_model=ThresholdResponse,
    dependencies=[Depends(limiter_threshold)],
)
def set_model_threshold(
    payload: ThresholdRequest,
    _admin: str = Depends(require_admin),
):
    """Dynamically update the spam decision threshold (Admin Only)."""
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail="Persistent threshold modification is disabled in demo mode on ephemeral storage.",
        )
    try:
        updated = pipeline_state.set_threshold(payload.threshold)
        return ThresholdResponse(threshold=updated)
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except RuntimeError as re:
        logger.error("Decision threshold persistence failure: %s", re)
        raise HTTPException(status_code=500, detail=str(re))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error while updating decision threshold.")
        raise HTTPException(
            status_code=500,
            detail="Failed to update decision threshold.",
        )


@router.post(
    "/model/retrain",
    response_model=EvaluateResponse,
    dependencies=[Depends(limiter_retrain)],
)
def retrain_model(
    config: RetrainRequest,
    _admin: str = Depends(require_admin),
):
    """Retrain the model pipeline with custom hyperparameters (Admin Only)."""
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail="Model retraining is disabled in demo mode.",
        )
    try:
        eval_results = pipeline_state.retrain(
            test_size=config.test_size,
            alpha=config.alpha,
            ngram_max=config.ngram_max,
            max_features=config.max_features,
        )
        return eval_results
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"Configuration error: {str(ve)}")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error while retraining model pipeline.")
        raise HTTPException(
            status_code=500,
            detail="Model retraining failed.",
        )
