import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.staticfiles import StaticFiles

from app.api.v1.analyze import router as analyze_router
from app.api.v1.scam import router as scam_router
from app.api.v1.charges import router as charges_router
from app.api.v1.screenshots import router as screenshots_router, UPLOAD_PATH
from app.core.config import get_settings
from app.core.metrics import metrics
from app.services.screenshot import MAX_BYTES

settings = get_settings()

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

APP_VERSION = "1.0.0-rc.1"

# Compiled frontend (single-origin deployment). Absent in development,
# where Vite serves the frontend on its own port.
FRONTEND_DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle hook for startup/shutdown."""
    logger.info("TrustLine starting. Environment: %s", settings.app_env)
    if FRONTEND_DIST.is_dir():
        logger.info("Serving compiled frontend from %s", FRONTEND_DIST)
    else:
        logger.info("No compiled frontend found — API-only mode.")
    if not settings.caimex_api_key:
        logger.warning("CAIMEX_API_KEY not set — all requests will return FALLBACK.")
    yield
    logger.info("TrustLine shutting down.")


app = FastAPI(
    title="TrustLine",
    description=(
        "Digital fraud protection for Zimbabwean mobile users. "
        "Analyses mobile-money messages for scam indicators and explains "
        "telecommunications and mobile-money charges against published "
        "tariff data."
    ),
    version=APP_VERSION,
    docs_url="/docs" if settings.is_development else None,
    redoc_url="/redoc" if settings.is_development else None,
    openapi_url="/openapi.json" if settings.is_development else None,
    lifespan=lifespan,
)


# ---------------------------------------------------------------------------
# Security middleware
# ---------------------------------------------------------------------------

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Security headers for all responses + no-store caching on APIs."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Sensitive API responses must never be cached
        if request.url.path.startswith("/api"):
            response.headers["Cache-Control"] = "no-store"
        if not settings.is_development:
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data:; "
                "font-src 'self'; "
                "connect-src 'self'; "
                "frame-ancestors 'none';"
            )
        return response


class RequestSizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject requests with body size exceeding the configured limit.

    Screenshot uploads get the larger 5 MB image limit; every other
    route is capped by MAX_REQUEST_BODY_BYTES.
    """

    async def dispatch(self, request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length and (
            not content_length.isascii()
            or not content_length.isdecimal()
            or len(content_length) > 19
        ):
            return JSONResponse(
                status_code=400, content={"detail": "Invalid Content-Length."}
            )
        limit = (
            MAX_BYTES
            if request.url.path == UPLOAD_PATH and request.method == "POST"
            else settings.max_request_body_bytes
        )
        if content_length and int(content_length) > limit:
            return JSONResponse(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                content={
                    "error": "Request body too large",
                    "detail": f"Maximum size: {limit} bytes",
                },
            )
        return await call_next(request)


app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestSizeLimitMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
    max_age=600,
)

# ---------------------------------------------------------------------------
# Routers (registered before the SPA catch-all so API routes always win)
# ---------------------------------------------------------------------------

app.include_router(analyze_router, prefix="/api/v1")
app.include_router(scam_router, prefix="/api/v1")
app.include_router(charges_router, prefix="/api/v1")
app.include_router(screenshots_router, prefix="/api/v1")


# ---------------------------------------------------------------------------
# Health endpoints (lightweight — no paid CAIMEx calls, no secrets)
# ---------------------------------------------------------------------------

@app.get("/health", tags=["Health"], summary="Legacy health check")
async def health():
    """Legacy health check — preserved for backward compatibility."""
    return {"status": "ok"}


@app.get("/api/health", tags=["Health"], summary="API health check")
async def api_health():
    """Lightweight liveness + version. No inference, no credentials."""
    return {
        "service": "TrustLine",
        "version": APP_VERSION,
        "status": "ok",
        "environment": settings.app_env,
        "metrics": metrics.snapshot(),
    }


# ---------------------------------------------------------------------------
# Single-origin static frontend (production)
# ---------------------------------------------------------------------------

if FRONTEND_DIST.is_dir():
    _assets = FRONTEND_DIST / "assets"
    if _assets.is_dir():
        app.mount("/assets", StaticFiles(directory=_assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa_fallback(full_path: str):
        """Serve the compiled SPA with history-mode routing.

        API routes are registered first, so they are never intercepted.
        Any remaining non-file path falls back to index.html so direct
        navigation and refreshes work client-side.
        """
        if full_path.startswith(
            ("api", "docs", "redoc", "openapi", "assets")
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        candidate = (FRONTEND_DIST / full_path).resolve()
        # Path traversal guard: stay inside the dist directory
        if (
            full_path
            and candidate.is_file()
            and str(candidate).startswith(str(FRONTEND_DIST.resolve()))
        ):
            return FileResponse(candidate)
        index = FRONTEND_DIST / "index.html"
        if index.is_file():
            return FileResponse(index)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
else:

    @app.get("/", include_in_schema=False)
    async def root():
        return JSONResponse(
            {
                "service": "TrustLine",
                "version": APP_VERSION,
                "status": "ok",
            }
        )


# ---------------------------------------------------------------------------
# Global exception handlers (sanitized — no internals leaked)
# ---------------------------------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Sanitize validation errors — no internal details leaked."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            "error": "Validation failed",
            "detail": "The request body did not meet the required schema.",
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch-all for unexpected errors — no stack traces in production."""
    logger.exception("Unhandled exception during request processing")
    if settings.is_development:
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"error": "Internal server error", "detail": str(exc)},
        )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred.",
        },
    )
