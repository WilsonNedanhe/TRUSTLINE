"""
Deterministic charge calculation engine.

All arithmetic uses ``decimal.Decimal`` — never floats — for exact
financial computation.

The engine is the ONLY authority for expected charges and verification
statuses. The AI layer may explain a result but can never override one.

Statuses
--------
- VERIFIED_CHARGE        — actual deduction matches the applicable
                           published tariff under the supplied conditions.
                           This does NOT prove the operator's entire
                           billing transaction was correct.
- POTENTIAL_DISCREPANCY  — actual and expected differ beyond tolerance.
- INSUFFICIENT_INFORMATION — essential inputs are missing; no expected
                           charge is produced.
- UNSUPPORTED_TARIFF      — no active tariff for the operator/service/
                           currency combination.

Hard rules
----------
- No expected charge is computed when essential information is missing.
- Currencies are never compared or converted; a currency without a
  matching tariff is UNSUPPORTED_TARIFF.
"""

import logging
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_UP, ROUND_DOWN, ROUND_HALF_UP, InvalidOperation

from app.core.tariff_registry import Tariff, find_tariff

logger = logging.getLogger(__name__)

# Comparison tolerance: half of the smallest typical money unit (1 cent
# in 2-decimal currencies). Anything within this is a rounding match.
TOLERANCE = Decimal("0.005")

_ROUNDING_MODES = {
    "UP": ROUND_UP,
    "DOWN": ROUND_DOWN,
    "HALF_UP": ROUND_HALF_UP,
}


class ChargeCalculationError(ValueError):
    """Malformed numeric input or an internally inconsistent calculation."""


@dataclass
class BreakdownLine:
    label: str
    amount: Decimal

    def as_dict(self) -> dict:
        return {"label": self.label, "amount": str(self.amount)}


@dataclass
class ChargeResult:
    status: str
    operator: str | None = None
    service_type: str | None = None
    currency: str | None = None
    actual_charge: Decimal | None = None
    expected_charge: Decimal | None = None
    difference: Decimal | None = None
    calculation_breakdown: list[BreakdownLine] = field(default_factory=list)
    tariff: Tariff | None = None
    missing_information: list[str] = field(default_factory=list)


def parse_amount(value) -> Decimal:
    """
    Parse a user- or AI-supplied amount into a Decimal.

    Rejects: None, empty, negative, non-finite, and malformed values.
    Raises ChargeCalculationError with a user-safe message.
    """
    if value is None or (isinstance(value, str) and not value.strip()):
        raise ChargeCalculationError("Amount is required.")

    raw = str(value).strip().replace(",", "").replace("$", "").replace("ZWL", "").replace("ZWG", "")
    try:
        amount = Decimal(raw)
    except (InvalidOperation, ValueError):
        raise ChargeCalculationError(
            "The amount could not be read as a number. Please check and try again."
        )

    if not amount.is_finite():
        raise ChargeCalculationError("The amount is not a valid finite number.")

    if amount < 0:
        raise ChargeCalculationError("Amounts cannot be negative.")

    return amount


def _apply_rounding(value: Decimal, rule: str) -> Decimal:
    """Apply a tariff rounding rule of the form MODE_DECIMALS (e.g. UP_2)."""
    try:
        mode_name, decimals = rule.rsplit("_", 1)
        mode = _ROUNDING_MODES[mode_name]
        quantum = Decimal(1).scaleb(-int(decimals))
    except (ValueError, KeyError):
        logger.warning("Unknown rounding rule %r — defaulting to HALF_UP_2.", rule)
        quantum = Decimal("0.01")
        mode = ROUND_HALF_UP
    return value.quantize(quantum, rounding=mode)


def _tier_charge(tariff: Tariff, transaction_amount: Decimal) -> Decimal | None:
    """Resolve the tiered charge for a transaction amount, if tiers exist."""
    if not tariff.tiers:
        return None
    for tier in tariff.tiers:
        if tier.up_to is None or transaction_amount <= tier.up_to:
            return tier.charge
    # Unreachable: last tier always has up_to=None
    return tariff.tiers[-1].charge


def calculate_expected_charge(
    *,
    operator: str,
    service_type: str,
    currency: str,
    usage_quantity: "Decimal | str | None" = None,
    transaction_amount: "Decimal | str | None" = None,
    as_of: date | None = None,
) -> ChargeResult:
    """
    Compute the expected charge for a service under the applicable tariff.

    Both usage_quantity and transaction_amount may be supplied as Decimal
    or as a numeric string; they are converted to Decimal internally.
    """
    result = ChargeResult(
        status="INSUFFICIENT_INFORMATION",
        operator=operator,
        service_type=service_type,
        currency=currency,
    )

    # Coerce string inputs to Decimal
    if isinstance(usage_quantity, str):
        try:
            usage_quantity = Decimal(usage_quantity)
        except (InvalidOperation, ValueError):
            result.missing_information.append(
                f"Usage quantity {usage_quantity!r} is not a valid number."
            )
            return result
    if isinstance(transaction_amount, str):
        try:
            transaction_amount = Decimal(transaction_amount)
        except (InvalidOperation, ValueError):
            result.missing_information.append(
                f"Transaction amount {transaction_amount!r} is not a valid number."
            )
            return result

    if not operator or not service_type or not currency:
        result.missing_information.append(
            "Operator, service type, and currency are all required to look up a tariff."
        )
        return result

    tariff = find_tariff(operator, service_type, currency, as_of)

    if tariff is None:
        result.status = "UNSUPPORTED_TARIFF"
        result.missing_information.append(
            f"No active tariff found for {operator} / {service_type} in {currency}. "
            "TrustLine does not convert between currencies or guess rates."
        )
        return result

    result.tariff = tariff
    components: list[BreakdownLine] = []

    # ---- Fixed fee -------------------------------------------------------
    subtotal = Decimal("0")
    if tariff.fixed_fee > 0:
        subtotal += tariff.fixed_fee
        components.append(BreakdownLine("Fixed fee", tariff.fixed_fee))

    # ---- Per-unit charge --------------------------------------------------
    if tariff.rate is not None:
        if usage_quantity is None:
            result.missing_information.append(
                f"Usage quantity (in {tariff.billing_unit}) is required for this tariff."
            )
            return result
        if usage_quantity <= 0:
            result.missing_information.append(
                "Usage quantity must be greater than zero."
            )
            return result
        per_unit = (tariff.rate * usage_quantity).quantize(Decimal("0.000001"))
        subtotal += per_unit
        components.append(
            BreakdownLine(
                f"Usage: {usage_quantity} {tariff.billing_unit}(s) × "
                f"{tariff.rate} {currency}",
                per_unit,
            )
        )

    # ---- Percentage fee --------------------------------------------------
    if tariff.percentage_fee is not None:
        if transaction_amount is None:
            result.missing_information.append(
                "Transaction amount is required to apply the percentage fee."
            )
            return result
        pct = (transaction_amount * tariff.percentage_fee / Decimal("100")).quantize(
            Decimal("0.000001")
        )
        subtotal += pct
        components.append(
            BreakdownLine(
                f"Percentage fee: {tariff.percentage_fee}% of {transaction_amount} {currency}",
                pct,
            )
        )

    # ---- Tiered transaction charge ---------------------------------------
    if tariff.tiers:
        if transaction_amount is None:
            result.missing_information.append(
                "Transaction amount is required to select the correct fee tier."
            )
            return result
        tier_charge = _tier_charge(tariff, transaction_amount)
        subtotal += tier_charge
        tier_label = next(
            (
                f"up to {t.up_to} {currency}"
                for t in tariff.tiers
                if t.up_to is not None and transaction_amount <= t.up_to
            ),
            "highest tier",
        )
        components.append(
            BreakdownLine(
                f"Tiered transaction charge ({tier_label})", tier_charge
            )
        )

    # ---- Minimum / maximum constraints ------------------------------------
    if tariff.minimum_charge is not None and subtotal < tariff.minimum_charge:
        components.append(
            BreakdownLine("Minimum charge applied", tariff.minimum_charge)
        )
        subtotal = tariff.minimum_charge
    if tariff.maximum_charge is not None and subtotal > tariff.maximum_charge:
        components.append(
            BreakdownLine("Capped at maximum charge", -tariff.maximum_charge)
        )
        subtotal = tariff.maximum_charge

    # ---- Rounding ----------------------------------------------------------
    expected = _apply_rounding(subtotal, tariff.rounding_rule)
    components.append(BreakdownLine(f"Rounding ({tariff.rounding_rule})", expected))

    result.expected_charge = expected
    result.calculation_breakdown = components
    # Caller must supply actual_charge to move to VERIFIED/DISCREPANCY
    result.missing_information.append(
        "Actual deducted amount is required to compare against the expected charge."
    )
    return result


def compare_with_actual(result: ChargeResult, actual_charge: Decimal) -> ChargeResult:
    """
    Compare an actual deduction against a computed expected charge.

    Requires a non-INSUFFICIENT, non-UNSUPPORTED result with an expected
    charge already present.
    """
    if result.expected_charge is None:
        # Cannot compare — keep the existing status
        return result

    result.actual_charge = actual_charge
    difference = (actual_charge - result.expected_charge).quantize(Decimal("0.01"))
    result.difference = difference

    if abs(difference) <= TOLERANCE:
        result.status = "VERIFIED_CHARGE"
        result.missing_information = []
    else:
        result.status = "POTENTIAL_DISCREPANCY"
        result.calculation_breakdown.append(
            BreakdownLine("Actual deduction", actual_charge)
        )
        result.calculation_breakdown.append(
            BreakdownLine("Difference (actual − expected)", difference)
        )

    return result
