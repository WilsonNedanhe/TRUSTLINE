"""
Phase 4 scam-detection service.

Responsibilities
----------------
- Redact sensitive data before transmission.
- Detect prompt-injection attempts and surface them in the response.
- Build the versioned CAIMEx request using the system prompt from prompts.py.
- Apply a request timeout and controlled retries with exponential backoff.
- Strip markdown code fences before JSON parsing.
- Parse and validate the AI response with Pydantic.
- Sanitize AI output (no unverified phone numbers or URLs reach the user).
- Validate verdict/risk-level consistency.
- Ground red flags in the sanitized message.
- Guarantee fallback responses are never classified as genuine.
- Attach runtime metadata: model, latency_ms, token counts.
- Return a safe fallback (UNCERTAIN) on any unrecoverable error.
- Never log raw message content or API credentials.
"""

import asyncio
import json
import logging
import re
import time
from openai import AsyncOpenAI, APITimeoutError, APIConnectionError, RateLimitError, OpenAIError

from app.core.language import SAFETY
from app.core.config import get_settings
from app.core.security import detect_injection_attempt
from app.core.redaction import redact
from app.core.sanitizer import sanitize_response_fields
from app.core.grounding import ground_red_flags
from app.core.prompts import (
    SCAM_DETECTION_SYSTEM_PROMPT,
    SCAM_DETECTION_PROMPT_VERSION,
    LANGUAGE_INSTRUCTION,
)
from app.models.scam_schemas import ScamAnalyzeResponse, Verdict, RiskLevel, Confidence
from app.core.metrics import metrics

logger = logging.getLogger(__name__)

_RETRYABLE = (APITimeoutError, APIConnectionError, RateLimitError)
_FENCE_RE = re.compile(r"^```(?:json)?\s*([\s\S]*?)\s*```$", re.MULTILINE)

# Retry backoff: 0.5s, 1s, 2s... capped at 4s between attempts
_BACKOFF_BASE_SECONDS = 0.5
_BACKOFF_MAX_SECONDS = 4.0


def _strip_fences(text: str) -> str:
    match = _FENCE_RE.search(text.strip())
    return match.group(1) if match else text.strip()


def _validate_consistency(verdict: str, risk_level: str) -> None:
    """
    Raise ValueError if verdict and risk_level are inconsistent.

    Consistency rules:
    - SCAM should not have LOW or UNKNOWN risk
    - LIKELY_GENUINE should not have HIGH risk
    """
    if verdict == "SCAM" and risk_level in ("LOW", "UNKNOWN"):
        raise ValueError(f"Inconsistent: verdict={verdict} with risk_level={risk_level}")
    if verdict == "LIKELY_GENUINE" and risk_level == "HIGH":
        raise ValueError(f"Inconsistent: verdict={verdict} with risk_level={risk_level}")


def _fallback(
    injection_detected: bool,
    redaction_applied: bool,
    reason: str,
    language: str = "en",
) -> ScamAnalyzeResponse:
    copy = SAFETY[language]
    response = ScamAnalyzeResponse(
        verdict=Verdict.UNCERTAIN,
        risk_level=RiskLevel.UNKNOWN,
        confidence=Confidence.LOW,
        red_flags=[],
        explanation=copy["explanation"],
        recommended_actions=copy["actions"],
        language=language,
        disclaimer=copy["disclaimer"],
        injection_attempt_detected=injection_detected,
        redaction_applied=redaction_applied,
        prompt_version=SCAM_DETECTION_PROMPT_VERSION,
        analysis_source="FALLBACK",
        fallback_reason=reason if language == "en" else copy["reason"],
        model=None,
        latency_ms=None,
        prompt_tokens=None,
        completion_tokens=None,
    )
    # Defense in depth: a fallback must never be classified as genuine
    # (the constructor hard-codes UNCERTAIN, but this guard also protects
    # against future edits).
    if response.verdict in (Verdict.LIKELY_GENUINE, Verdict.SCAM):
        logger.error("Fallback response escaped neutral verdict — forcing UNCERTAIN.")
        response.verdict = Verdict.UNCERTAIN
        response.risk_level = RiskLevel.UNKNOWN
        response.confidence = Confidence.LOW
    return response


def _safe_fallback_reason(internal_reason: str) -> str:
    """
    Map an internal failure cause to a user-safe, non-revealing reason.

    Internal exception class names, HTTP statuses, and endpoint details
    are never surfaced to the client — they remain in server logs only.
    """
    mapping = {
        "api key not configured": "Service not configured for live analysis.",
        "timeout": "The analysis service timed out. Please try again shortly.",
        "connection": "The analysis service is temporarily unreachable. Please try again shortly.",
        "rate limit": "The analysis service is busy. Please try again shortly.",
        "json": "The analysis service returned an unreadable response. Please try again shortly.",
        "validation": "The analysis could not be completed safely. Please try again.",
        "unavailable": "The analysis service is temporarily unavailable. Please try again shortly.",
    }
    lowered = internal_reason.lower()
    for key, safe in mapping.items():
        if key in lowered:
            return safe
    # Generic catch-all that reveals nothing internal
    return "The analysis service is temporarily unavailable. Please try again shortly."


def _parse_ai_response(
    raw: str,
    language: str,
    injection_detected: bool,
    redaction_applied: bool,
    model_used: str | None,
    latency_ms: int,
    prompt_tokens: int | None,
    completion_tokens: int | None,
    sanitized_message: str,
) -> ScamAnalyzeResponse:
    cleaned = _strip_fences(raw)
    data = json.loads(cleaned)

    if not isinstance(data, dict) or data.get("language") != language:
        raise ValueError("Response language mismatch")
    verdict = data["verdict"]
    risk_level = data.get("risk_level", "UNKNOWN")

    # Validate consistency before constructing the response
    _validate_consistency(verdict, risk_level)

    # Sanitize free-text fields: strip unverified phone numbers, URLs,
    # card numbers, and national IDs from everything shown to the user.
    red_flags, explanation, recommended_actions = sanitize_response_fields(
        red_flags=data.get("red_flags", []),
        explanation=data["explanation"],
        recommended_actions=data.get("recommended_actions", []),
    )

    # Drop any red flag that is not grounded in the sanitized message
    red_flags = ground_red_flags(red_flags, sanitized_message, verdict, generic_flag=SAFETY[language]["generic_flag"])

    return ScamAnalyzeResponse(
        verdict=verdict,
        risk_level=risk_level,
        confidence=data.get("confidence", Confidence.MEDIUM),
        red_flags=red_flags,
        explanation=explanation,
        recommended_actions=recommended_actions,
        language=language,
        disclaimer=SAFETY[language]["disclaimer"],
        injection_attempt_detected=injection_detected,
        redaction_applied=redaction_applied,
        prompt_version=SCAM_DETECTION_PROMPT_VERSION,
        analysis_source="LIVE_AI",
        fallback_reason=None,
        model=model_used,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
    )


async def scam_analyze(message: str, language: str = "en") -> ScamAnalyzeResponse:
    settings = get_settings()

    logger.info(
        "scam_analyze: model=%s base_url=%s timeout=%ss retries=%d",
        settings.caimex_model,
        settings.caimex_base_url,
        settings.caimex_timeout,
        settings.caimex_max_retries,
    )

    injection_detected = detect_injection_attempt(message)
    redacted_message, redaction_applied = redact(message)

    if not settings.caimex_api_key:
        logger.warning("CAIMEX_API_KEY is not set — returning fallback.")
        return _fallback(
            injection_detected, redaction_applied,
            _safe_fallback_reason("api key not configured"),
            language=language,
        )

    lang_instruction = LANGUAGE_INSTRUCTION.get(language, LANGUAGE_INSTRUCTION["en"])
    user_content = (
        f"Message to analyse:\n\"\"\"\n{redacted_message}\n\"\"\""
    )

    attempts = settings.caimex_max_retries + 1
    last_error: Exception | None = None

    # Use async context manager so the HTTP connection is properly closed
    async with AsyncOpenAI(
        api_key=settings.caimex_api_key,
        base_url=settings.caimex_base_url,
        timeout=settings.caimex_timeout,
        max_retries=0,
    ) as client:
        for attempt in range(1, attempts + 1):
            t0 = time.perf_counter()
            try:
                completion = await client.chat.completions.create(
                    model=settings.caimex_model,
                    temperature=0.1,
                    messages=[
                        {"role": "system", "content": SCAM_DETECTION_SYSTEM_PROMPT + "\n" + lang_instruction},
                        {"role": "user", "content": user_content},
                    ],
                )

                latency_ms = int((time.perf_counter() - t0) * 1000)
                model_used = getattr(completion, "model", settings.caimex_model)
                usage = getattr(completion, "usage", None)
                prompt_tokens = getattr(usage, "prompt_tokens", None) if usage else None
                completion_tokens = getattr(usage, "completion_tokens", None) if usage else None

                logger.info(
                    "CAIMEx OK: attempt=%d/%d model=%s latency=%dms prompt_tokens=%s completion_tokens=%s",
                    attempt, attempts, model_used, latency_ms, prompt_tokens, completion_tokens,
                )

                raw = completion.choices[0].message.content
                return _parse_ai_response(
                    raw, language, injection_detected, redaction_applied,
                    model_used, latency_ms, prompt_tokens, completion_tokens,
                    sanitized_message=redacted_message,
                )

            except _RETRYABLE as exc:
                last_error = exc
                latency_ms = int((time.perf_counter() - t0) * 1000)
                logger.warning(
                    "CAIMEx transient error: attempt=%d/%d type=%s latency=%dms",
                    attempt, attempts, type(exc).__name__, latency_ms,
                )
                if attempt < attempts:
                    backoff = min(
                        _BACKOFF_BASE_SECONDS * (2 ** (attempt - 1)),
                        _BACKOFF_MAX_SECONDS,
                    )
                    logger.info("Retrying in %.1fs (controlled backoff)", backoff)
                    await asyncio.sleep(backoff)

            except OpenAIError as exc:
                latency_ms = int((time.perf_counter() - t0) * 1000)
                status = getattr(exc, "status_code", "n/a")
                logger.error(
                    "CAIMEx non-retryable error: type=%s status=%s latency=%dms",
                    type(exc).__name__, status, latency_ms,
                )
                metrics.record_error(type(exc).__name__)
                internal_reason = f"api error: {type(exc).__name__} http {status}"
                return _fallback(
                    injection_detected, redaction_applied,
                    _safe_fallback_reason(internal_reason),
                    language=language,
                )

            except json.JSONDecodeError as exc:
                logger.error(
                    "CAIMEx response not valid JSON: col=%d (attempt %d/%d)",
                    exc.colno, attempt, attempts,
                )
                metrics.record_error("JSONDecodeError")
                return _fallback(
                    injection_detected, redaction_applied,
                    _safe_fallback_reason("json error"),
                    language=language,
                )

            except (KeyError, ValueError, TypeError, IndexError, AttributeError) as exc:
                logger.error(
                    "CAIMEx response failed schema validation: %s (attempt %d/%d)",
                    type(exc).__name__, attempt, attempts,
                )
                metrics.record_error(type(exc).__name__)
                return _fallback(
                    injection_detected, redaction_applied,
                    _safe_fallback_reason("validation error"),
                    language=language,
                )

    logger.error(
        "CAIMEx unavailable after %d attempt(s): %s",
        attempts, type(last_error).__name__ if last_error else "unknown",
    )
    return _fallback(
        injection_detected, redaction_applied,
        _safe_fallback_reason(
            f"unavailable after {attempts} attempts: {type(last_error).__name__ if last_error else ''}"
        ),
        language=language,
    )
