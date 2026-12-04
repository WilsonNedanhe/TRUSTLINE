import asyncio

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.metrics import metrics
from app.core.rate_limit import check_rate_limit, get_concurrent, increment_concurrent, decrement_concurrent
from app.models.vision import ExtractionResult
from app.services.screenshot import FORMATS, MAX_BYTES, InvalidScreenshot, prepare_screenshot
from app.services.vision import configured, extract_screenshot

router = APIRouter(prefix="/scam", tags=["Scam Detection"])
UPLOAD_PATH = "/api/v1/scam/extract-image"
GLOBAL_SLOT = "global-screenshot"


@router.get("/screenshot-availability")
async def availability(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"enabled": configured(get_settings())}


@router.post("/extract-image", response_model=ExtractionResult, openapi_extra={
    "requestBody": {"required": True, "content": {
        mime: {"schema": {"type": "string", "format": "binary"}} for mime in FORMATS
    }}
})
async def extract_image(request: Request, response: Response) -> ExtractionResult:
    response.headers["Cache-Control"] = "no-store"
    s = get_settings()
    client = request.client.host if request.client else "unknown"
    for identity, limit in ((client, min(5, s.rate_limit_rpm)), (GLOBAL_SLOT, min(30, s.rate_limit_global_rpm))):
        allowed, retry = check_rate_limit(identity, UPLOAD_PATH, limit)
        if not allowed:
            metrics.record_rate_limited()
            raise HTTPException(429, "Too many screenshot requests.", headers={"Retry-After": str(retry)})
    mime = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if mime not in FORMATS:
        raise HTTPException(415, "Upload a PNG, JPEG or WebP image.")
    if get_concurrent(client) >= s.rate_limit_concurrent or get_concurrent(GLOBAL_SLOT) >= 2:
        raise HTTPException(503, "Screenshot processing is busy. Try again shortly.")
    increment_concurrent(client)
    increment_concurrent(GLOBAL_SLOT)
    data = bytearray()
    try:
        async with asyncio.timeout(20):
            async for chunk in request.stream():
                if len(data) + len(chunk) > MAX_BYTES:
                    raise HTTPException(413, "Screenshot exceeds 5 MB.")
                data.extend(chunk)
        pixels = await run_in_threadpool(prepare_screenshot, data, mime)
        data.clear()
        return await extract_screenshot(pixels)
    except TimeoutError:
        raise HTTPException(408, "Upload timed out.") from None
    except InvalidScreenshot:
        raise HTTPException(422, "Invalid, damaged or oversized screenshot.") from None
    finally:
        data.clear()
        decrement_concurrent(GLOBAL_SLOT)
        decrement_concurrent(client)
