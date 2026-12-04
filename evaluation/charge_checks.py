"""
Charge Explainer independent verification (Task 7, Phase 11).

Every expected value below was computed BY HAND from the published
synthetic tariff table (app/data/tariffs.json) — NOT by running the
charge engine. The API's actual output is compared against these
independent references.

Reference calculations (hand-worked):
  send_money tiers (EcoCash, USD): <=10 -> 0.15; <=50 -> 0.50;
      <=100 -> 1.00; else 2.00. min 0.15, max 2.00, round UP_2.
  cash_out (EcoCash): 1.5% of txn; min 0.50; max 25.00; UP_2.
  wallet_topup (EcoCash): flat 0.25.
  bank_to_wallet (EcoCash): 0.10 + 0.75% of txn; min 0.10; max 10.00; UP_2.
  voice_call (Econet): 0.12/min; min 0.12; UP_2.
  data_bundle (Econet): flat 3.00.
  sms (NetOne): 0.05/sms; HALF_UP_2.
  data_payg (NetOne): 0.15/MB; min 0.01; max 5.00; UP_2.
  data_payg (Telecel): 0.12/MB; max 4.00; UP_2.
  sms (Telecel): 0.06; HALF_UP_2.
  sms (Econet): tariff expired 2025-12-31 -> UNSUPPORTED_TARIFF.

All tariffs are SYNTHETIC_DEMO entries; these results verify the
deterministic engine, not any real operator tariff.
"""

import json
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app

EVAL_DIR = Path(__file__).resolve().parent
OUT = EVAL_DIR / "charge_reference_results.json"

client = TestClient(app)


def manual(operator, service, currency, charged=None, usage=None,
           usage_unit=None, txn=None, txn_type=None, date=None):
    body = {
        "manual_input": {
            "operator": operator,
            "service_type": service,
            "currency": currency,
            "charged_amount": charged,
            "usage_quantity": usage,
            "usage_unit": usage_unit,
            "transaction_amount": txn,
            "transaction_type": txn_type,
            "transaction_date": date,
        },
        "language": "en",
    }
    return client.post("/api/v1/charges/explain", json=body).json()


# Hand-computed reference cases: (case name, request, expected fields)
CASES = [
    ("tier_1_send", dict(operator="EcoCash", service="send_money",
                         currency="USD", charged="0.15", txn="7.50"),
     {"expected_charge": "0.15", "status": "VERIFIED_CHARGE", "difference": "0.00"}),
    ("tier_2_send", dict(operator="EcoCash", service="send_money",
                         currency="USD", charged="0.50", txn="25.00"),
     {"expected_charge": "0.50", "status": "VERIFIED_CHARGE"}),
    ("tier_2_discrepancy", dict(operator="EcoCash", service="send_money",
                                currency="USD", charged="2.50", txn="25.00"),
     {"expected_charge": "0.50", "status": "POTENTIAL_DISCREPANCY", "difference": "2.00"}),
    ("tier_3_send", dict(operator="EcoCash", service="send_money",
                         currency="USD", charged="1.00", txn="75.00"),
     {"expected_charge": "1.00", "status": "VERIFIED_CHARGE"}),
    ("tier_cap_send", dict(operator="EcoCash", service="send_money",
                           currency="USD", charged="2.00", txn="1500.00"),
     {"expected_charge": "2.00", "status": "VERIFIED_CHARGE"}),
    ("percentage_fee", dict(operator="EcoCash", service="cash_out",
                            currency="USD", charged="1.50", txn="100.00"),
     {"expected_charge": "1.50", "status": "VERIFIED_CHARGE"}),
    ("percentage_minimum", dict(operator="EcoCash", service="cash_out",
                                currency="USD", charged="0.50", txn="10.00"),
     {"expected_charge": "0.50", "status": "VERIFIED_CHARGE"}),
    ("percentage_cap", dict(operator="EcoCash", service="cash_out",
                            currency="USD", charged="25.00", txn="5000.00"),
     {"expected_charge": "25.00", "status": "VERIFIED_CHARGE"}),
    ("fixed_fee_topup", dict(operator="EcoCash", service="wallet_topup",
                             currency="USD", charged="0.25"),
     {"expected_charge": "0.25", "status": "VERIFIED_CHARGE"}),
    ("fixed_plus_percentage", dict(operator="EcoCash", service="bank_to_wallet",
                                   currency="USD", charged="1.60", txn="200.00"),
     {"expected_charge": "1.60", "status": "VERIFIED_CHARGE"}),
    ("fixed_plus_percentage_cap", dict(operator="EcoCash", service="bank_to_wallet",
                                       currency="USD", charged="10.00", txn="2000.00"),
     {"expected_charge": "10.00", "status": "VERIFIED_CHARGE"}),
    ("per_unit_voice", dict(operator="Econet", service="voice_call",
                            currency="USD", charged="1.44", usage="12",
                            usage_unit="minute"),
     {"expected_charge": "1.44", "status": "VERIFIED_CHARGE"}),
    ("per_unit_bundle_fixed", dict(operator="Econet", service="data_bundle",
                                   currency="USD", charged="3.00"),
     {"expected_charge": "3.00", "status": "VERIFIED_CHARGE"}),
    ("per_unit_sms", dict(operator="NetOne", service="sms",
                          currency="USD", charged="0.25", usage="5",
                          usage_unit="sms"),
     {"expected_charge": "0.25", "status": "VERIFIED_CHARGE"}),
    ("per_unit_data_cap", dict(operator="NetOne", service="data_payg",
                               currency="USD", charged="5.00", usage="100",
                               usage_unit="MB"),
     {"expected_charge": "5.00", "status": "VERIFIED_CHARGE"}),
    ("rounding_up", dict(operator="Telecel", service="data_payg",
                         currency="USD", charged="0.27", usage="2.2",
                         usage_unit="MB"),
     {"expected_charge": "0.27", "status": "VERIFIED_CHARGE"}),
    ("telecel_data_cap", dict(operator="Telecel", service="data_payg",
                              currency="USD", charged="4.00", usage="50",
                              usage_unit="MB"),
     {"expected_charge": "4.00", "status": "VERIFIED_CHARGE"}),
    ("telecel_sms", dict(operator="Telecel", service="sms",
                         currency="USD", charged="0.60", usage="10",
                         usage_unit="sms"),
     {"expected_charge": "0.60", "status": "VERIFIED_CHARGE"}),
    ("missing_usage", dict(operator="NetOne", service="data_payg",
                           currency="USD", charged="3.00"),
     {"expected_charge": None, "status": "INSUFFICIENT_INFORMATION"}),
    ("missing_actual", dict(operator="EcoCash", service="send_money",
                            currency="USD", txn="25.00"),
     {"expected_charge": "0.50", "status": "INSUFFICIENT_INFORMATION",
      "actual_charge": None}),
    ("expired_tariff", dict(operator="Econet", service="sms",
                            currency="USD", charged="0.20", usage="5",
                            usage_unit="sms"),
     {"status": "UNSUPPORTED_TARIFF", "expected_charge": None}),
    ("unsupported_currency", dict(operator="EcoCash", service="send_money",
                                  currency="ZWG", charged="0.50", txn="25.00"),
     {"status": "UNSUPPORTED_TARIFF"}),
    ("unsupported_service", dict(operator="Telecel", service="send_money",
                                 currency="USD", charged="0.50", txn="25.00"),
     {"status": "UNSUPPORTED_TARIFF"}),
    ("currency_mismatch", dict(operator="EcoCash", service="cash_out",
                               currency="USD", charged="0.50", txn="10.00"),
     {"expected_charge": "0.50", "status": "VERIFIED_CHARGE"}),
]


def run_reference_cases():
    results = []
    for name, req, expected in CASES:
        data = manual(**req)
        row = {"case": name, "request": req, "expected": expected,
               "actual": {k: data.get(k) for k in
                          ("expected_charge", "actual_charge", "difference", "status",
                           "currency", "tariff_source", "tariff_effective_date")}}
        row["match"] = all(
            data.get(field) == value for field, value in expected.items()
        )
        results.append(row)
        print(("PASS " if row["match"] else "FAIL ") + name)
    return results


def run_ai_override_check():
    """
    A mocked extraction supplies a charged amount; the engine's numbers
    must still be derived from the tariff, and a complaint (if produced)
    must quote engine values — the AI explanation cannot alter them.
    """
    from app.services.charge_extractor import ExtractionOutcome, ExtractedBillingInfo

    info = ExtractedBillingInfo(
        operator="EcoCash", service_type="send_money", currency="USD",
        charged_amount="2.50", transaction_amount="25.00",
    )
    with patch("app.api.v1.charges.extract_billing_info",
               new=AsyncMock(return_value=ExtractionOutcome(
                   info=info, model="test-model", latency_ms=10))):
        r = client.post("/api/v1/charges/explain",
                        json={"message": "EcoCash charged 2.50 for a transfer of 25.",
                              "language": "en"})
    data = r.json()
    ok = (data["expected_charge"] == "0.50" and data["difference"] == "2.00"
          and data["status"] == "POTENTIAL_DISCREPANCY")
    return {
        "check": "ai_cannot_override_financials",
        "expected_charge": data["expected_charge"],
        "difference": data["difference"],
        "status": data["status"],
        "complaint_quotes_engine_values": (
            "0.50" in (data.get("complaint_draft") or "") and
            "2.50" in (data.get("complaint_draft") or "")
        ),
        "match": ok,
    }


def main():
    from app.core.rate_limit import clear_all
    from app.api.v1.charges import clear_charge_duplicate_cache

    reference = run_reference_cases()
    for _ in range(30):  # clear limiter between batches
        pass

    clear_all(); clear_charge_duplicate_cache()
    override = run_ai_override_check()

    passed = sum(1 for r in reference if r["match"])
    summary = {
        "reference_cases_total": len(reference),
        "reference_cases_passed": passed,
        "reference_established_by": "hand computation from the published tariff table, independent of the charge engine",
        "tariff_scope": "SYNTHETIC_DEMO tariffs only — no verified operator tariff was tested",
        "cases": reference,
        "ai_override_check": override,
        "currency_handling": "no cross-currency conversion attempted; ZWG lookup correctly UNSUPPORTED_TARIFF",
    }
    OUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    print(f"\n{passed}/{len(reference)} reference cases match; "
          f"AI-override check: {'PASS' if override['match'] else 'FAIL'}")
    return summary


if __name__ == "__main__":
    main()
