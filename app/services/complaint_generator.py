"""
Polite customer-support enquiry generator.

Only drafts an enquiry when a POTENTIAL_DISCREPANCY is detected. The
draft:
- is polite and factual — never accuses an operator of fraud or of
  deliberate overcharging;
- includes sanitized transaction details, the published tariff
  reference, and the deterministic calculation breakdown;
- is never sent automatically (the user copies and sends it themselves);
- contains no unverified contact information (the user addresses it to
  their provider's official channel).
"""

import logging

from app.core.tariff_registry import Tariff
from app.services.charge_engine import ChargeResult

logger = logging.getLogger(__name__)


def _format_breakdown(result: ChargeResult) -> str:
    lines = []
    for line in result.calculation_breakdown:
        lines.append(f"  - {line.label}: {line.amount}")
    return "\n".join(lines)


def build_complaint_draft(
    result: ChargeResult,
    operator: str,
    service_type: str,
    currency: str,
    transaction_date: str | None = None,
    transaction_type: str | None = None,
    usage_quantity: str | None = None,
    usage_unit: str | None = None,
) -> str | None:
    """
    Draft a polite support enquiry for a potential discrepancy.

    Returns None for any status other than POTENTIAL_DISCREPANCY.
    """
    if result.status != "POTENTIAL_DISCREPANCY":
        return None

    tariff: Tariff | None = result.tariff
    date_line = f" on {transaction_date}" if transaction_date else ""
    type_line = f" ({transaction_type})" if transaction_type else ""
    usage_line = (
        f"\n- Usage recorded: {usage_quantity} {usage_unit or 'units'}"
        if usage_quantity
        else ""
    )

    source_line = (
        f"According to the tariff published at {tariff.source_url} "
        f"(effective {tariff.effective_date.isoformat()}), "
        if tariff
        else ""
    )

    return (
        f"Dear {operator} Customer Support,\n"
        f"\n"
        f"I would like to kindly request a review of a recent charge on my "
        f"{service_type.replace('_', ' ')} service{type_line}{date_line}.\n"
        f"\n"
        f"Details of the charge:\n"
        f"- Service: {service_type.replace('_', ' ')}\n"
        f"- Amount deducted: {currency} {result.actual_charge}{usage_line}\n"
        f"\n"
        f"{source_line}I understood the expected charge to be "
        f"{currency} {result.expected_charge}, calculated as follows:\n"
        f"{_format_breakdown(result)}\n"
        f"\n"
        f"The difference between the deducted and expected amounts is "
        f"{currency} {result.difference}.\n"
        f"\n"
        f"I would be grateful if you could help me understand this charge, "
        f"or correct it if an error has occurred. I am happy to provide "
        f"further details.\n"
        f"\n"
        f"Thank you for your time and assistance.\n"
        f"\n"
        f"Kind regards,\n"
        f"[Your name and registered number]"
    )
