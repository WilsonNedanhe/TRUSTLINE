"""
Tariff registry loader.

Loads and validates the tariff registry from JSON, provides lookup by
operator + service category + currency, and enforces effective/expiry
dates and verification status.

CRITICAL POLICY
---------------
- Every tariff carries a ``verification_status``:
    * SYNTHETIC_DEMO — fabricated demonstration data, must never be
      presented as an official rate.
    * VERIFIED       — checked against the operator's official published
      tariff (source_url recorded, last_verified set).
- The loader never invents or interpolates tariffs.
- Expired tariffs are excluded from lookups.
- Currency is part of the lookup key: no cross-currency fallback and
  no conversion is ever performed.
"""

import json
import logging
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "tariffs.json"

SUPPORTED_VERIFICATION_STATUSES = {"SYNTHETIC_DEMO", "VERIFIED"}

SUPPORTED_OPERATORS = {"Econet", "EcoCash", "NetOne", "Telecel"}

SUPPORTED_CURRENCIES = {"USD", "ZWG"}

SERVICE_CATEGORIES = [
    "send_money",
    "cash_out",
    "wallet_topup",
    "bank_to_wallet",
    "voice_call",
    "sms",
    "data_bundle",
    "data_payg",
]


class TariffLookupError(Exception):
    """Raised when no applicable tariff can be found."""


@dataclass(frozen=True)
class Tier:
    up_to: Decimal | None  # exclusive upper bound of transaction amount
    charge: Decimal


@dataclass(frozen=True)
class Tariff:
    id: str
    operator: str
    service_category: str
    currency: str
    rate: Decimal | None            # per billing_unit
    billing_unit: str
    fixed_fee: Decimal
    percentage_fee: Decimal | None  # percent of transaction amount
    tiers: tuple[Tier, ...]
    minimum_charge: Decimal | None
    maximum_charge: Decimal | None
    tax_included: bool
    rounding_rule: str
    effective_date: date
    expiry_date: date | None
    source_url: str
    verification_status: str
    last_verified: date | None

    def active_on(self, on: date | None = None) -> bool:
        ref = on or date.today()
        if ref < self.effective_date:
            return False
        if self.expiry_date and ref > self.expiry_date:
            return False
        return True

    @property
    def is_verified(self) -> bool:
        return self.verification_status == "VERIFIED"


def _to_decimal(value) -> Decimal | None:
    if value is None or value == "":
        return None
    return Decimal(str(value))


def _to_date(value) -> date | None:
    if not value:
        return None
    return date.fromisoformat(value)


def _parse_tariff(raw: dict) -> Tariff:
    tiers = tuple(
        Tier(up_to=_to_decimal(t.get("up_to")), charge=Decimal(str(t["charge"])))
        for t in raw.get("tiers", [])
    )
    return Tariff(
        id=raw["id"],
        operator=raw["operator"],
        service_category=raw["service_category"],
        currency=raw["currency"],
        rate=_to_decimal(raw.get("rate")),
        billing_unit=raw["billing_unit"],
        fixed_fee=Decimal(str(raw.get("fixed_fee") or "0")),
        percentage_fee=_to_decimal(raw.get("percentage_fee")),
        tiers=tiers,
        minimum_charge=_to_decimal(raw.get("minimum_charge")),
        maximum_charge=_to_decimal(raw.get("maximum_charge")),
        tax_included=bool(raw.get("tax_included", True)),
        rounding_rule=raw.get("rounding_rule", "HALF_UP_2"),
        effective_date=_to_date(raw["effective_date"]),
        expiry_date=_to_date(raw.get("expiry_date")),
        source_url=raw["source_url"],
        verification_status=raw["verification_status"],
        last_verified=_to_date(raw.get("last_verified")),
    )


def _load_registry(path: Path = REGISTRY_PATH) -> list[Tariff]:
    with open(path, encoding="utf-8") as fh:
        payload = json.load(fh)

    tariffs = []
    for raw in payload.get("tariffs", []):
        try:
            tariff = _parse_tariff(raw)
        except Exception:
            logger.exception(
                "Skipping malformed tariff entry id=%s", raw.get("id", "unknown")
            )
            continue
        if tariff.verification_status not in SUPPORTED_VERIFICATION_STATUSES:
            logger.error(
                "Unknown verification_status on tariff %s — skipping.", tariff.id
            )
            continue
        tariffs.append(tariff)

    logger.info("Loaded %d tariffs from registry.", len(tariffs))
    return tariffs


@lru_cache(maxsize=1)
def get_tariffs() -> tuple[Tariff, ...]:
    """Load the registry once per process. Returns an immutable tuple."""
    return tuple(_load_registry())


def find_tariff(
    operator: str,
    service_category: str,
    currency: str,
    as_of: date | None = None,
) -> Tariff | None:
    """
    Find the active tariff for operator + service + currency.

    Returns None when no active tariff exists (unsupported combination,
    unknown currency, or expired entries).
    Never converts between currencies.
    """
    for tariff in get_tariffs():
        if (
            tariff.operator == operator
            and tariff.service_category == service_category
            and tariff.currency == currency
        ):
            if tariff.active_on(as_of):
                return tariff
            logger.info(
                "Tariff %s matched but is expired/not yet effective.", tariff.id
            )
            return None
    return None


def list_operators() -> list[str]:
    return sorted(SUPPORTED_OPERATORS)


def list_service_categories() -> list[str]:
    return sorted(SERVICE_CATEGORIES)


def list_currencies() -> list[str]:
    return sorted(SUPPORTED_CURRENCIES)
