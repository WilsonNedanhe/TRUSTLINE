"""
Phase 8 — Charge Explainer API.

POST /api/v1/charges/explain

Accepts either a pasted deduction notification or structured manual
input. Extracts billing information (CAIMEx or manual), runs the
deterministic Decimal calculation engine, compares actual vs expected,
and returns a structured explanation — including a polite complaint
draft when a potential discrepancy is found.

Reuses the Phase 7 security stack: rate limiting (per-client, global,
concurrent), input validation, redaction, prompt-injection detection,
response sanitization, metrics, and duplicate-submission detection.
"""

import logging
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, HTTPException, Request, status, Response

from app.core.config import get_settings
from app.core.charge_prompts import CHARGE_DISCLAIMER
from app.core.rate_limit import (
    check_rate_limit,
    increment_concurrent,
    decrement_concurrent,
    get_concurrent,
)
from app.core.metrics import metrics
from app.models.charge_schemas import (
    ChargeExplainRequest,
    ChargeExplainResponse,
    ChargeExplainErrorResponse,
    ChargeStatus,
    ManualChargeInput,
)
from app.services.charge_engine import (
    ChargeResult,
    calculate_expected_charge,
    compare_with_actual,
    parse_amount,
    ChargeCalculationError,
)
from app.services.charge_extractor import extract_billing_info
from app.services.charge_language import localize_charge
from app.services.complaint_generator import build_complaint_draft
from app.core.security import compute_message_hash

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(prefix="/charges", tags=["Charge Explainer"])

# In-memory duplicate-submission cache (per client, last 100 hashes)
_recent_charge_hashes: dict[str, list[str]] = {}


def clear_charge_duplicate_cache() -> None:
    """For testing only."""
    _recent_charge_hashes.clear()


def _insufficient(
    explanation: str,
    missing: list[str],
    operator: str | None = None,
    service_type: str | None = None,
    currency: str | None = None,
    analysis_source: str = "FALLBACK",
    recommended_actions: list[str] | None = None,
    extracted_input: dict | None = None,
) -> ChargeExplainResponse:
    return ChargeExplainResponse(
        status=ChargeStatus.INSUFFICIENT_INFORMATION,
        operator=operator,
        service_type=service_type,
        currency=currency,
        missing_information=missing,
        explanation=explanation,
        recommended_actions=recommended_actions
        or [
            "Check the deduction notification for the missing details and "
            "resubmit, or use manual input mode.",
            "Contact your operator's official support channel if you still "
            "believe the charge is incorrect.",
        ],
        analysis_source=analysis_source,
        extracted_input=extracted_input,
        disclaimer=CHARGE_DISCLAIMER,
    )


def _unsupported(
    explanation: str,
    operator: str | None,
    service_type: str | None,
    currency: str | None,
) -> ChargeExplainResponse:
    return ChargeExplainResponse(
        status=ChargeStatus.UNSUPPORTED_TARIFF,
        operator=operator,
        service_type=service_type,
        currency=currency,
        missing_information=[
            "No active tariff available for this operator, service, and "
            "currency combination."
        ],
        explanation=explanation,
        recommended_actions=[
            "Verify the operator, service, and currency, then try again.",
            "If the details are correct, this tariff may not yet be in "
            "TrustLine's registry.",
        ],
        analysis_source="MANUAL_INPUT",
        disclaimer=CHARGE_DISCLAIMER,
    )


def _build_success_response(
    result: ChargeResult,
    *,
    operator: str,
    service_type: str,
    currency: str,
    analysis_source: str,
    model: str | None,
    latency_ms: int | None,
    usage_quantity: str | None = None,
    usage_unit: str | None = None,
    transaction_date: str | None = None,
    transaction_type: str | None = None,
    redaction_applied: bool = False,
    injection_attempt_detected: bool = False,
    extracted_input: dict | None = None,
) -> ChargeExplainResponse:
    tariff = result.tariff

    tariff_note = (
        " The applied tariff is a SYNTHETIC DEMONSTRATION entry, not an "
        "officially verified operator rate."
        if tariff and not tariff.is_verified
        else ""
    )

    if result.status == "VERIFIED_CHARGE":
        explanation = (
            f"Your {service_type.replace('_', ' ')} charge of "
            f"{currency} {result.actual_charge} matches the applicable "
            f"tariff (expected {currency} {result.expected_charge}) under "
            f"the information supplied.{tariff_note} This confirms the "
            f"deduction matches the tariff — it does not prove the "
            f"operator's entire billing transaction was correct."
        )
        recommended = [
            "No action is required for this charge.",
            "Keep your notification until you have confirmed your balance.",
        ]
        complaint = None
    elif result.status == "POTENTIAL_DISCREPANCY":
        direction = "more" if (result.difference or 0) > 0 else "less"
        explanation = (
            f"Your {service_type.replace('_', ' ')} deduction of "
            f"{currency} {result.actual_charge} differs from the tariff-"
            f"expected {currency} {result.expected_charge} by "
            f"{currency} {result.difference} ({direction} than expected)."
            f"{tariff_note} There may be a legitimate reason — such as a "
            f"different plan, promotion, or tax treatment — so please "
            f"verify with your operator before concluding an error occurred."
        )
        recommended = [
            "Review the calculation breakdown and confirm the details you "
            "supplied are correct.",
            "Use the drafted enquiry below to ask your operator about this "
            f"charge through their official support channel.",
            "Preserve the original deduction notification (screenshot) as "
            "reference while the enquiry is open.",
        ]
        complaint = build_complaint_draft(
            result,
            operator=operator,
            service_type=service_type,
            currency=currency,
            transaction_date=transaction_date,
            transaction_type=transaction_type,
            usage_quantity=usage_quantity,
            usage_unit=usage_unit,
        )
    elif result.status == "UNSUPPORTED_TARIFF":
        return _unsupported(
            explanation=(
                f"No active tariff is available for {operator} / "
                f"{service_type} in {currency}. TrustLine never converts "
                f"between currencies or guesses rates, so no expected charge "
                f"can be produced."
            ),
            operator=operator,
            service_type=service_type,
            currency=currency,
        )
    else:  # INSUFFICIENT_INFORMATION
        # The expected charge may still be computable (e.g. the tariff
        # inputs are complete but the actual deduction was not supplied).
        # Return it when present; only the comparison is impossible.
        if result.expected_charge is not None:
            explanation = (
                f"TrustLine could not complete the comparison: "
                f"{'; '.join(result.missing_information).lower()} "
                f"The tariff-expected charge for this service is "
                f"{currency} {result.expected_charge}. Supply the deducted "
                f"amount to compare."
            )
        else:
            explanation = (
                "Essential information is missing, so no expected charge "
                "was calculated. TrustLine never estimates a charge when "
                "required details are absent."
            )
        return ChargeExplainResponse(
            status=ChargeStatus.INSUFFICIENT_INFORMATION,
            operator=operator,
            service_type=service_type,
            currency=currency,
            actual_charge=None,
            expected_charge=str(result.expected_charge)
            if result.expected_charge is not None else None,
            difference=None,
            calculation_breakdown=[
                line.as_dict() for line in result.calculation_breakdown
            ],
            tariff_source=tariff.source_url if tariff else None,
            tariff_effective_date=tariff.effective_date.isoformat()
            if tariff else None,
            tariff_verification=tariff.verification_status if tariff else None,
            missing_information=result.missing_information,
            explanation=explanation,
            recommended_actions=[
                "Supply the missing details and explain again — the "
                "tariff lookup already found a matching entry.",
                "Check the notification for the deducted amount.",
            ],
            analysis_source=analysis_source,
            model=model,
            latency_ms=latency_ms,
            extracted_input=extracted_input,
            disclaimer=CHARGE_DISCLAIMER,
        )

    return ChargeExplainResponse(
        status=ChargeStatus(result.status),
        operator=operator,
        service_type=service_type,
        currency=currency,
        actual_charge=str(result.actual_charge) if result.actual_charge is not None else None,
        expected_charge=str(result.expected_charge) if result.expected_charge is not None else None,
        difference=str(result.difference) if result.difference is not None else None,
        calculation_breakdown=[line.as_dict() for line in result.calculation_breakdown],
        tariff_source=tariff.source_url if tariff else None,
        tariff_effective_date=tariff.effective_date.isoformat() if tariff else None,
        tariff_verification=tariff.verification_status if tariff else None,
        missing_information=result.missing_information,
        explanation=explanation,
        recommended_actions=recommended,
        complaint_draft=complaint,
        analysis_source=analysis_source,
        extracted_input=extracted_input,
        model=model,
        latency_ms=latency_ms,
        disclaimer=CHARGE_DISCLAIMER,
    )


@router.post(
    "/explain",
    response_model=ChargeExplainResponse,
    responses={
        400: {"model": ChargeExplainErrorResponse, "description": "Invalid input"},
        422: {"description": "Validation error"},
        429: {"model": ChargeExplainErrorResponse, "description": "Rate limit exceeded"},
        500: {"model": ChargeExplainErrorResponse, "description": "Explanation failed"},
        503: {"model": ChargeExplainErrorResponse, "description": "Service overloaded"},
    },
    summary="Explain a telecommunications or mobile-money charge",
    description=(
        "Submit a pasted deduction notification or structured manual input. "
        "TrustLine extracts the billing details (AI-assisted for messages), "
        "computes the expected charge deterministically against published "
        "tariff data, and explains any difference. Financial amounts and "
        "verification statuses always come from the deterministic backend "
        "engine — the AI layer only extracts and explains."
    ),
)
async def explain_charge(
    request: ChargeExplainRequest,
    http_request: Request,
    response: Response,
) -> ChargeExplainResponse:
    # ------------------------------------------------------------------
    # Security: client identification + rate limiting (Phase 7 stack)
    # ------------------------------------------------------------------
    client_id = http_request.client.host if http_request.client else "unknown"

    allowed, retry_after = check_rate_limit(
        client_id,
        endpoint="/api/v1/charges/explain",
        limit=settings.rate_limit_rpm,
    )
    if not allowed:
        metrics.record_rate_limited()
        response.headers["Retry-After"] = str(retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Rate limit exceeded. Retry after {retry_after} seconds.",
            headers={"Retry-After": str(retry_after)},
        )

    allowed_global, retry_global = check_rate_limit(
        "global-charges",
        endpoint="/api/v1/charges/explain",
        limit=settings.rate_limit_global_rpm,
    )
    if not allowed_global:
        metrics.record_rate_limited()
        response.headers["Retry-After"] = str(retry_global)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Service is temporarily overloaded. Please try again later.",
            headers={"Retry-After": str(retry_global)},
        )

    if get_concurrent(client_id) >= settings.rate_limit_concurrent:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Too many concurrent requests. Wait for your previous request to complete.",
        )

    # Duplicate submission (message mode only)
    if request.message:
        msg_hash = compute_message_hash(request.message)
        cache = _recent_charge_hashes.setdefault(client_id, [])
        if msg_hash in cache:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This message was recently analysed. Please wait before resubmitting.",
            )
        cache.append(msg_hash)
        if len(cache) > 100:
            del cache[:-100]

    # ------------------------------------------------------------------
    # Route: manual input (deterministic, no CAIMEx) or message (CAIMEx)
    # ------------------------------------------------------------------
    increment_concurrent(client_id)
    try:
        if request.manual_input is not None:
            result = await _explain_from_manual(request.manual_input)
        else:
            result = await _explain_from_message(request.message)
        details = request.manual_input.model_dump() if request.manual_input else result.extracted_input or {}
        return localize_charge(result, request.language, details)

    except ChargeCalculationError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except HTTPException:
        raise
    except Exception:
        logger.exception("Unexpected error during charge explanation")
        metrics.record_error("ChargeExplainError")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="The charge explanation failed. Please try again.",
        )
    finally:
        decrement_concurrent(client_id)


async def _explain_from_manual(
    manual: ManualChargeInput,
) -> ChargeExplainResponse:
    """Deterministic path: no CAIMEx involvement at all."""
    usage = None
    if manual.usage_quantity:
        usage = parse_amount(manual.usage_quantity)
        if usage == 0:
            usage = None

    transaction = None
    if manual.transaction_amount:
        transaction = parse_amount(manual.transaction_amount)

    result = calculate_expected_charge(
        operator=manual.operator,
        service_type=manual.service_type,
        currency=manual.currency,
        usage_quantity=usage,
        transaction_amount=transaction,
    )

    if result.expected_charge is not None and manual.charged_amount:
        actual = parse_amount(manual.charged_amount)
        result = compare_with_actual(result, actual)
    elif manual.charged_amount is None:
        # Engine already flagged the missing actual amount
        pass

    return _build_success_response(
        result,
        operator=manual.operator,
        service_type=manual.service_type,
        currency=manual.currency,
        analysis_source="MANUAL_INPUT",
        model=None,
        latency_ms=None,
        usage_quantity=manual.usage_quantity,
        usage_unit=manual.usage_unit,
        transaction_date=manual.transaction_date,
        transaction_type=manual.transaction_type,
    )


def _info_to_prefill(info) -> dict:
    """Sanitized extraction snapshot for user review/correction in the UI."""
    return {
        "operator": info.operator,
        "service_type": info.service_type,
        "currency": info.currency,
        "charged_amount": info.charged_amount,
        "usage_quantity": info.usage_quantity,
        "usage_unit": info.usage_unit,
        "transaction_amount": info.transaction_amount,
        "transaction_type": info.transaction_type,
        "transaction_date": info.transaction_date,
    }


async def _explain_from_message(
    message: str,
) -> ChargeExplainResponse:
    """AI-assisted extraction, deterministic calculation."""
    outcome = await extract_billing_info(message)

    if outcome.info is None:
        return _insufficient(
            explanation=(
                "TrustLine could not extract billing information from this "
                "message. You can enter the details manually below, or try "
                "again in a moment. " + (outcome.reason or "")
            ),
            missing=["Billing details could not be extracted from the message."],
            analysis_source="FALLBACK",
            recommended_actions=[
                "Use manual input mode to enter the operator, service, and "
                "amounts directly.",
                "Check that the notification clearly states the operator, "
                "service, and deducted amount.",
            ],
        )

    info = outcome.info
    prefill = _info_to_prefill(info)

    if not info.operator or not info.service_type or not info.currency:
        missing = []
        if not info.operator:
            missing.append("Operator could not be determined from the message.")
        if not info.service_type:
            missing.append("Service type could not be determined from the message.")
        if not info.currency:
            missing.append("Currency could not be determined from the message.")
        return _insufficient(
            explanation=(
                "The message does not state enough information to look up a "
                "tariff. Please review the extracted details, correct them, "
                "and resubmit — or use manual input mode."
            ),
            missing=missing + info.missing_information,
            operator=info.operator,
            service_type=info.service_type,
            currency=info.currency,
            analysis_source="LIVE_AI" if outcome.model else "FALLBACK",
            extracted_input=prefill,
        )

    usage = None
    if info.usage_quantity:
        try:
            usage = parse_amount(info.usage_quantity)
        except ChargeCalculationError:
            usage = None

    transaction = None
    if info.transaction_amount:
        try:
            transaction = parse_amount(info.transaction_amount)
        except ChargeCalculationError:
            transaction = None

    result = calculate_expected_charge(
        operator=info.operator,
        service_type=info.service_type,
        currency=info.currency,
        usage_quantity=usage,
        transaction_amount=transaction,
    )

    if result.expected_charge is not None and info.charged_amount:
        actual = parse_amount(info.charged_amount)
        result = compare_with_actual(result, actual)

    return _build_success_response(
        result,
        operator=info.operator,
        service_type=info.service_type,
        currency=info.currency,
        analysis_source="LIVE_AI" if outcome.model else "FALLBACK",
        model=outcome.model,
        latency_ms=outcome.latency_ms,
        usage_quantity=info.usage_quantity,
        usage_unit=info.usage_unit,
        transaction_date=info.transaction_date,
        transaction_type=info.transaction_type,
        extracted_input=prefill,
    )
