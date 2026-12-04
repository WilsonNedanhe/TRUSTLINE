import logging
from fastapi import APIRouter, HTTPException, Request, status, Response

from app.models.scam_schemas import ScamAnalyzeRequest, ScamAnalyzeResponse, ScamAnalyzeErrorResponse
from app.services.scam_analyzer import scam_analyze
from app.core.security import InputValidationError, compute_message_hash
from app.core.rate_limit import (
    check_rate_limit,
    increment_concurrent,
    decrement_concurrent,
    get_concurrent,
)
from app.core.metrics import metrics
from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/scam", tags=["Scam Detection"])

# In-memory cache for duplicate-submission detection (last 100 hashes per client)
_recent_hashes: dict[str, list[str]] = {}


def clear_duplicate_cache() -> None:
    """Clear the duplicate-submission hash cache. For testing only."""
    _recent_hashes.clear()


@router.post(
    "/analyze",
    response_model=ScamAnalyzeResponse,
    responses={
        400: {"model": ScamAnalyzeErrorResponse, "description": "Invalid input"},
        422: {"description": "Validation error"},
        429: {"model": ScamAnalyzeErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ScamAnalyzeErrorResponse, "description": "Analysis failed"},
        503: {"model": ScamAnalyzeErrorResponse, "description": "Service overloaded"},
    },
    summary="Analyse a message for scam indicators",
    description=(
        "Submit a mobile-money or SMS message for scam detection. "
        "Returns a structured verdict with risk level, red flags, explanation, "
        "recommended actions, and a disclaimer. "
        "Supports English (en), Shona (sn), and Ndebele (nd) responses. "
        "Sensitive information is redacted before transmission to the AI layer. "
        "Rate limit: {limit} requests per minute per client."
    ).format(limit=settings.rate_limit_rpm),
)
async def analyze_scam(
    request: ScamAnalyzeRequest,
    http_request: Request,
    response: Response,
) -> ScamAnalyzeResponse:
    # ---------------------------------------------------------------------------
    # 1. Client identification (use direct IP, not X-Forwarded-For)
    # ---------------------------------------------------------------------------
    client_id = http_request.client.host if http_request.client else "unknown"

    # ---------------------------------------------------------------------------
    # 2. Rate limiting — per-client
    # ---------------------------------------------------------------------------
    allowed, retry_after = check_rate_limit(
        client_id,
        endpoint="/api/v1/scam/analyze",
        limit=settings.rate_limit_rpm,
        window_seconds=60,
    )
    if not allowed:
        metrics.record_rate_limited()
        response.headers["Retry-After"] = str(retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    # ---------------------------------------------------------------------------
    # 3. Rate limiting — global
    # ---------------------------------------------------------------------------
    allowed_global, retry_global = check_rate_limit(
        "global",
        endpoint="/api/v1/scam/analyze",
        limit=settings.rate_limit_global_rpm,
        window_seconds=60,
    )
    if not allowed_global:
        metrics.record_rate_limited()
        response.headers["Retry-After"] = str(retry_global)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Service is temporarily overloaded. Please try again later.",
            headers={"Retry-After": str(retry_global)},
        )

    # ---------------------------------------------------------------------------
    # 4. Concurrent inference limit
    # ---------------------------------------------------------------------------
    concurrent = get_concurrent(client_id)
    if concurrent >= settings.rate_limit_concurrent:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Too many concurrent requests. Wait for your previous analysis to complete.",
        )

    # ---------------------------------------------------------------------------
    # 5. Duplicate-submission detection
    # ---------------------------------------------------------------------------
    msg_hash = compute_message_hash(request.language + "\n" + request.message)
    if client_id not in _recent_hashes:
        _recent_hashes[client_id] = []
    if msg_hash in _recent_hashes[client_id]:
        logger.info("Duplicate submission detected for client %s", client_id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This message was recently analysed. Please wait before resubmitting.",
        )
    # Add to cache (keep last 100)
    _recent_hashes[client_id].append(msg_hash)
    if len(_recent_hashes[client_id]) > 100:
        _recent_hashes[client_id] = _recent_hashes[client_id][-100:]

    # ---------------------------------------------------------------------------
    # 6. Perform analysis
    # ---------------------------------------------------------------------------
    increment_concurrent(client_id)
    try:
        result = await scam_analyze(
            message=request.message,
            language=request.language,
        )

        # Record metrics
        if result.analysis_source == "LIVE_AI":
            metrics.record_live_analysis(
                result.latency_ms or 0,
                result.prompt_tokens,
                result.completion_tokens,
            )
        else:
            metrics.record_fallback()

        return result

    except InputValidationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except Exception as exc:
        logger.exception("Unexpected error during scam analysis")
        metrics.record_error(type(exc).__name__)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Analysis failed. Please try again.",
        )
    finally:
        decrement_concurrent(client_id)
