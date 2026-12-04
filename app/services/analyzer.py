"""
CAIMEx analysis service.

Submits the sanitized message to the CAIMEx (OpenAI-compatible) API
using a carefully constructed system prompt, then parses and validates
the structured JSON response.
"""

import json
import logging
from openai import AsyncOpenAI, OpenAIError

from app.core.language import SAFETY
from app.core.prompts import SCAM_DETECTION_SYSTEM_PROMPT, LANGUAGE_INSTRUCTION
from app.core.redaction import redact
from app.core.sanitizer import sanitize_response_fields
from app.core.config import get_settings
from app.core.security import detect_injection_attempt
from app.models.schemas import AnalyzeResponse, Verdict, Confidence

logger = logging.getLogger(__name__)

def fallback(language: str, injection_detected: bool) -> AnalyzeResponse:
    copy = SAFETY[language]
    return AnalyzeResponse(
        verdict=Verdict.UNCERTAIN, confidence=Confidence.LOW, red_flags=[],
        explanation=copy["explanation"], recommended_actions=copy["actions"],
        language=language, injection_attempt_detected=injection_detected, analysis_source="FALLBACK",
    )


async def analyze_message(message: str, language: str = "en") -> AnalyzeResponse:
    """
    Send the message to CAIMEx for fraud analysis.

    Returns a validated AnalyzeResponse. Falls back to UNCERTAIN if the
    API call fails or the response cannot be parsed.
    """
    settings = get_settings()
    injection_detected = detect_injection_attempt(message)

    if not settings.caimex_api_key:
        logger.warning("No CAIMEX_API_KEY configured — returning fallback response.")
        return fallback(language, injection_detected)

    client = AsyncOpenAI(
        api_key=settings.caimex_api_key,
        base_url=settings.caimex_base_url,
    )

    sanitized, _ = redact(message)
    user_content = f"Message to analyze:\n{sanitized}"

    try:
        completion = await client.chat.completions.create(
            model=settings.caimex_model,
            response_format={"type": "json_object"},
            temperature=0.1,  # low temperature for consistent, deterministic verdicts
            messages=[
                {"role": "system", "content": SCAM_DETECTION_SYSTEM_PROMPT + "\n" + LANGUAGE_INSTRUCTION[language]},
                {"role": "user", "content": user_content},
            ],
        )

        raw = completion.choices[0].message.content

        data = json.loads(raw)
        if data.get("language") != language:
            raise ValueError("Response language mismatch")
        flags, explanation, actions = sanitize_response_fields(
            red_flags=data.get("red_flags", []), explanation=data["explanation"],
            recommended_actions=data.get("recommended_actions", [])
        )
        response = AnalyzeResponse(
            verdict=data["verdict"],
            confidence=data.get("confidence", "MEDIUM"),
            red_flags=flags,
            explanation=explanation,
            recommended_actions=actions,
            language=data.get("language", language),
            injection_attempt_detected=injection_detected,
        )
        return response

    except (OpenAIError, ValueError, KeyError, TypeError, AttributeError, IndexError) as exc:
        logger.warning("Legacy analysis failed (%s)", type(exc).__name__)
        return fallback(language, injection_detected)
    finally:
        await client.close()
