"""
Minimal FastAPI application for DevSecOps pipeline demonstration.

This isn't meant to be a production app — it's a testing target
for the security pipeline. It includes common patterns (auth,
database access, file handling) that security scanners love to
flag when implemented incorrectly.
"""

import os
import time
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# ── Logging setup ────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── App lifecycle ────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting up")
    yield
    logger.info("Application shutting down")


app = FastAPI(
    title="DevSecOps Demo API",
    version="1.0.0",
    description="Sample app for security pipeline testing",
    lifespan=lifespan,
)

# ── Middleware ────────────────────────────────────────────────

# CORS — restrictive defaults (adjust per environment)
allowed_origins = os.getenv("ALLOWED_ORIGINS", "").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins if allowed_origins != [""] else [],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to every response."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = (
        "max-age=31536000; includeSubDomains"
    )
    response.headers["Content-Security-Policy"] = "default-src 'self'"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.middleware("http")
async def request_timing(request: Request, call_next):
    """Track request latency for SLO monitoring."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    response.headers["X-Response-Time-Ms"] = f"{duration_ms:.2f}"

    # Log slow requests (useful for SRE alerting)
    if duration_ms > 500:
        logger.warning(
            "Slow request: %s %s took %.2fms",
            request.method,
            request.url.path,
            duration_ms,
        )

    return response


# ── Routes ───────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    """Kubernetes liveness/readiness probe endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": app.version,
    }


@app.get("/ready")
async def readiness_check():
    """
    Readiness probe — checks dependencies.
    In production, this would verify database connectivity,
    cache availability, and downstream service health.
    """
    checks = {
        "database": "ok",  # Replace with actual DB ping
        "cache": "ok",     # Replace with actual Redis ping
    }

    all_healthy = all(v == "ok" for v in checks.values())

    if not all_healthy:
        raise HTTPException(status_code=503, detail=checks)

    return {"status": "ready", "checks": checks}


@app.get("/")
async def root():
    return {
        "service": "devsecops-demo",
        "version": app.version,
        "docs": "/docs",
    }


@app.get("/api/v1/info")
async def info():
    """
    System info endpoint.
    Note: We deliberately DON'T expose environment variables,
    internal IPs, or stack traces. I've seen production APIs
    that leak all three.
    """
    return {
        "service": "devsecops-demo",
        "version": app.version,
        "environment": os.getenv("ENVIRONMENT", "unknown"),
        "region": os.getenv("AWS_REGION", "unknown"),
    }


# ── Error handlers ───────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """
    Catch-all error handler.
    NEVER expose stack traces or internal details in production.
    Log the full error server-side, return generic message to client.
    """
    logger.error(
        "Unhandled exception: %s %s — %s",
        request.method,
        request.url.path,
        str(exc),
        exc_info=True,
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "request_id": request.headers.get("X-Request-ID", "unknown"),
        },
    )
