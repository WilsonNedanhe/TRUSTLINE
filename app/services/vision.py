import asyncio
import base64
import logging
from time import perf_counter

import httpx
from openai import AsyncOpenAI

from app.core.config import Settings, get_settings
from app.core.metrics import metrics
from app.core.vision_prompt import VISION_PROMPT
from app.models.vision import ExtractionResult, Transcription

GATEWAY = "https://api.caimex.ai/v1"
# The SDK's debug records can contain the entire request or response.
logging.getLogger("openai._base_client").setLevel(logging.WARNING)
logging.getLogger("openai._response").setLevel(logging.WARNING)


def configured(s: Settings) -> bool:
    return bool(s.screenshot_enabled and s.screenshot_reviewed_workspace
                and len(s.screenshot_hosting_country.strip()) == 2 and s.caimex_api_key
                and s.caimex_base_url.rstrip("/") == GATEWAY
                and s.caimex_vision_model and s.caimex_vision_model != "caimex/auto")


def vision_client(s: Settings) -> AsyncOpenAI:
    headers = {"x-caimex-cache": "false"}
    if s.screenshot_reviewed_workspace:
        headers["X-Workspace-Id"] = str(s.screenshot_reviewed_workspace)
    return AsyncOpenAI(
        api_key=s.caimex_api_key, base_url=GATEWAY, default_headers=headers,
        max_retries=0, timeout=min(s.caimex_timeout, 30),
        http_client=httpx.AsyncClient(follow_redirects=False),
    )


def approved_model(row, s: Settings) -> bool:
    return (
        row.id == s.caimex_vision_model
        and getattr(row, "kind", None) == "chat"
        and "image" in (getattr(row, "input_modalities", None) or [])
        and "text" in (getattr(row, "output_modalities", None) or [])
        and getattr(row, "hosting_kind", None) == "self_hosted"
        and getattr(row, "hosting_country", None) == s.screenshot_hosting_country.upper()
        and getattr(row, "zdr", None) is True
        and type(getattr(row, "data_retention_days", None)) is int
        and row.data_retention_days == 0
        and getattr(row, "may_train", None) is False
    )


async def request_transcription(client: AsyncOpenAI, model: str, pixels: bytes):
    """One paid call. Also used by the explicitly enabled synthetic benchmark."""
    url = "data:image/jpeg;base64," + base64.b64encode(pixels).decode("ascii")
    start = perf_counter()
    raw = await client.chat.completions.with_raw_response.create(
        model=model, max_tokens=2048, temperature=0,
        extra_body={"provider": {"allow_fallbacks": False}, "fallback_models": []},
        messages=[
            {"role": "system", "content": VISION_PROMPT},
            {"role": "user", "content": [
                {"type": "text", "text": "Transcribe the visible message text."},
                {"type": "image_url", "image_url": {"url": url}},
            ]},
        ],
    )
    elapsed = round((perf_counter() - start) * 1000)
    completion = raw.parse()
    return completion, elapsed, bool(raw.headers.get("x-caimex-modality-swap"))


def validate_completion(completion, model: str, swapped: bool) -> Transcription:
    if swapped or completion.model != model or not completion.choices:
        raise ValueError("Unverified model response")
    choice = completion.choices[0]
    if choice.finish_reason != "stop" or not choice.message.content:
        raise ValueError("Incomplete model response")
    return Transcription.model_validate_json(choice.message.content)


def unavailable() -> ExtractionResult:
    metrics.record_fallback()
    return ExtractionResult(extracted_text="", extraction_status="SERVICE_UNAVAILABLE",
                            warnings=["Screenshot extraction is unavailable. Use Paste Text."],
                            model=None, latency_ms=None, analysis_source="FALLBACK")


async def extract_screenshot(pixels: bytes) -> ExtractionResult:
    s = get_settings()
    if not configured(s):
        return unavailable()
    try:
        async with asyncio.timeout(40), vision_client(s) as client:
            catalog = await client.models.list(extra_query={"kind": "chat"})
            if not any(approved_model(row, s) for row in catalog.data):
                return unavailable()
            completion, elapsed, swapped = await request_transcription(client, s.caimex_vision_model, pixels)
            transcription = validate_completion(completion, s.caimex_vision_model, swapped)
    except Exception:
        # Provider exceptions can contain request bodies or customer text.
        metrics.record_error("ScreenshotExtraction")
        return unavailable()
    usage = completion.usage
    metrics.record_live_analysis(elapsed, usage.prompt_tokens if usage else None,
                                 usage.completion_tokens if usage else None)
    warnings = {
        "PARTIAL": ["Some text is unclear or cut off. Check the transcription before analysis."],
        "UNREADABLE": ["No readable message was extracted. Try a clearer screenshot or use Paste Text."],
        "SUCCESS": [],
    }
    return ExtractionResult(**transcription.model_dump(), warnings=warnings[transcription.extraction_status],
                            model=completion.model, latency_ms=elapsed, analysis_source="LIVE_AI")
