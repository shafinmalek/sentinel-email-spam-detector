"""Health check endpoint."""

from fastapi import APIRouter
from backend.app.state import pipeline_state, is_demo_mode

router = APIRouter(tags=["Health"])


@router.get("/health")
def get_health():
    """Verify backend health and active pipeline readiness."""
    pipeline_state.initialize()
    return {
        "status": "healthy",
        "service": "SENTINEL // Mail Threat Intelligence API",
        "version": "1.0.0",
        "engine": pipeline_state.engine_name,
        "model_fitted": pipeline_state.classifier is not None and pipeline_state.classifier.is_fitted,
        "demo_mode": is_demo_mode(),
    }
