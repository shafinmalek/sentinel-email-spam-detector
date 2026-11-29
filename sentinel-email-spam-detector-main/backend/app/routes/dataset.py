"""Dataset management, query, and CSV upload endpoints."""

import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, UploadFile, File, Query, Depends
from backend.app.schemas import (
    DatasetSummaryResponse,
    RecordsResponse,
)
from backend.app.state import pipeline_state, is_demo_mode
from backend.app.auth import require_admin
from backend.app.rate_limiter import limiter_upload, limiter_retrain

logger = logging.getLogger("sentinel.dataset_route")
router = APIRouter(tags=["Dataset"])

# 10 MB maximum upload size limit to prevent memory exhaustion
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024


@router.get("/dataset/summary", response_model=DatasetSummaryResponse)
def get_dataset_summary():
    """Retrieve summary statistics of the active dataset."""
    try:
        summary = pipeline_state.get_summary()
        return summary
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to generate dataset summary.")
        raise HTTPException(status_code=500, detail="Failed to generate dataset summary.")


@router.get("/dataset/records", response_model=RecordsResponse)
def get_dataset_records(
    search: Optional[str] = Query(None, description="Search query across message text"),
    label: Optional[str] = Query(None, description="Filter by class ('all', 'spam', 'ham')"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
):
    """Retrieve paginated, searchable, filterable dataset records."""
    try:
        records_data = pipeline_state.get_records(
            search=search, label=label, page=page, page_size=page_size
        )
        return records_data
    except HTTPException:
        raise
    except Exception:
        logger.exception("Failed to query dataset records.")
        raise HTTPException(status_code=500, detail="Failed to query dataset records.")


@router.post(
    "/dataset/upload",
    response_model=DatasetSummaryResponse,
    dependencies=[Depends(limiter_upload)],
)
async def upload_dataset(
    file: UploadFile = File(...),
    _admin: str = Depends(require_admin),
):
    """Upload a custom CSV dataset for model training and evaluation (Admin Only).

    Validates file extension, size (<= 10MB), and schema.
    """
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail="Dataset upload is disabled in demo mode on ephemeral storage.",
        )
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file format. Only .csv files are supported.",
        )

    try:
        content = await file.read()
        if len(content) > MAX_FILE_SIZE_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB.",
            )

        if len(content) == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty.",
            )

        # Upload and retrain pipeline
        clean_filename = file.filename.split("/")[-1].split("\\")[-1]
        summary = pipeline_state.upload_dataset(content, clean_filename)
        return summary
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=f"CSV Validation Error: {str(ve)}")
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error occurred while processing uploaded CSV dataset.")
        raise HTTPException(status_code=500, detail="Failed to process uploaded dataset.")


@router.post(
    "/dataset/reset",
    response_model=DatasetSummaryResponse,
    dependencies=[Depends(limiter_retrain)],
)
def reset_dataset(
    _admin: str = Depends(require_admin),
):
    """Reset to the default curated baseline sample dataset (Admin Only)."""
    if is_demo_mode():
        raise HTTPException(
            status_code=403,
            detail="Dataset reset is disabled in demo mode.",
        )
    try:
        summary = pipeline_state.reset_dataset()
        return summary
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error occurred while resetting dataset.")
        raise HTTPException(status_code=500, detail="Failed to reset dataset.")
