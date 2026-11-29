"""FastAPI application entrypoint for SENTINEL // Mail Threat Intelligence API.

Provides rate-limited, authenticated threat intelligence endpoints,
environment-gated documentation, configurable CORS, and production frontend serving.
"""

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.state import pipeline_state
from backend.app.routes import health, predict, analytics, dataset, model
from backend.app.rate_limiter import validate_proxy_configuration

logger = logging.getLogger("sentinel.main")
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
frontend_dist = PROJECT_ROOT / "frontend" / "dist"

ENVIRONMENT = os.getenv("ENVIRONMENT", "development").lower()
is_production = ENVIRONMENT in ("production", "prod")


def check_worker_configuration() -> None:
    """Enforce single-worker execution for current release.
    
    Multiple workers are unsupported due to the in-memory sliding window rate limiter
    and the singleton PipelineState.
    """
    for env_var in ("WEB_CONCURRENCY", "UVICORN_WORKERS", "WORKERS"):
        val = os.getenv(env_var)
        if val:
            try:
                count = int(val.strip())
                if count > 1:
                    raise RuntimeError(
                        f"Multi-worker configuration ({env_var}={count}) is unsupported in the current architecture. "
                        "SENTINEL requires single-worker execution (--workers 1) due to in-process rate limiting "
                        "and PipelineState singleton memory. For horizontal scaling, deploy independent single-worker replicas."
                    )
            except ValueError:
                pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Warm up and initialize pipeline on server startup; graceful shutdown on exit."""
    logger.info("Starting up SENTINEL Threat Intelligence API (Environment: %s)...", ENVIRONMENT)
    check_worker_configuration()
    validate_proxy_configuration()
    pipeline_state.initialize()
    logger.info("SENTINEL pipeline ready. Engine: %s", pipeline_state.engine_name)
    yield
    logger.info("SENTINEL service shutting down cleanly.")


app = FastAPI(
    title="SENTINEL // Email Threat Intelligence API",
    description="High-performance NLP backend providing TF-IDF feature extraction, threat classification, and Explainable AI token attribution.",
    version="1.0.0",
    docs_url=None if is_production else "/docs",
    redoc_url=None if is_production else "/redoc",
    openapi_url=None if is_production else "/openapi.json",
    lifespan=lifespan,
)


def get_cors_origins() -> list:
    """Retrieve allowed CORS origins from environment or default to local development."""
    env_origins = os.getenv("CORS_ORIGINS")
    if env_origins:
        return [origin.strip() for origin in env_origins.split(",") if origin.strip()]
    return [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]


app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Sanitize unhandled internal errors without leaking sensitive stack traces or internal paths."""
    logger.exception("Unhandled server exception processing request to %s", request.url.path)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred while processing the request."},
    )


# Register all API routes under /api
app.include_router(health.router, prefix="/api")
app.include_router(predict.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(dataset.router, prefix="/api")
app.include_router(model.router, prefix="/api")

# Mount production assets if compiled frontend exists
if (frontend_dist / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="static_assets")


@app.get("/favicon.svg")
def favicon():
    """Serve favicon if frontend is compiled."""
    fav = frontend_dist / "favicon.svg"
    if fav.is_file():
        return FileResponse(fav)
    raise HTTPException(status_code=404, detail="Favicon not found")


@app.get("/")
def root(request: Request):
    """Serve single-page frontend app to browsers, or service JSON telemetry to API clients."""
    accept = request.headers.get("accept", "")
    # If a browser requests the root URL, serve the production index.html
    if "text/html" in accept and frontend_dist.is_dir() and (frontend_dist / "index.html").is_file():
        return FileResponse(frontend_dist / "index.html")

    docs_target = None if is_production else "/docs"
    return {
        "service": "SENTINEL // Mail Threat Intelligence API",
        "documentation": docs_target or "disabled_in_production",
        "status": "online",
        "environment": ENVIRONMENT,
    }


@app.get("/{full_path:path}")
def catch_all_spa(request: Request, full_path: str):
    """Fallback catch-all to route SPA client requests to index.html in production."""
    accept = request.headers.get("accept", "")
    if "text/html" in accept and frontend_dist.is_dir() and (frontend_dist / "index.html").is_file():
        return FileResponse(frontend_dist / "index.html")
    raise HTTPException(status_code=404, detail="Resource not found")
