# TrustLine ZW — Phase 8: Intelligent Charge Explainer Specification

**Status**: Implemented (synthetic demonstration tariffs only)  
**Version**: 1.0 · 2026-12-04

## 1. Objective

Help Zimbabwean mobile users understand telecommunications and mobile-money
deductions by combining CAIMEx-powered information extraction with
deterministic, exact-decimal Python calculations against a tariff registry.

## 2. Acceptance criteria

| # | Criterion | Verification |
|---|---|---|
| AC-1 | Financial arithmetic uses `decimal.Decimal` exclusively — never floats | Engine unit tests assert exact decimal results |
| AC-2 | Four statuses: VERIFIED_CHARGE, POTENTIAL_DISCREPANCY, INSUFFICIENT_INFORMATION, UNSUPPORTED_TARIFF | Engine + API tests |
| AC-3 | No expected charge when essential information is missing | `test_missing_usage_for_usage_tariff` etc. |
| AC-4 | No cross-currency comparison or conversion, ever | `test_unsupported_currency` |
| AC-5 | Expired tariffs are never applied | `test_expired_tariff_is_unsupported` |
| AC-6 | Negative, non-finite, and malformed amounts are rejected | Schema + engine tests |
| AC-7 | AI-extracted fields pass Pydantic validation; unknown values become null | `ExtractedBillingInfo` validators |
| AC-8 | The AI layer can never supply or override financial amounts | Engine is the sole authority; API recomputes after extraction |
| AC-9 | Complaint drafts exist only for POTENTIAL_DISCREPANCY, are polite, and are never auto-sent | Complaint generator tests |
| AC-10 | All Phase 7 protections apply to the new endpoint (rate limits, redaction, injection detection, size limits, sanitized errors) | API tests |
| AC-11 | Unsupported tariffs are never presented as verified results | Frontend + API tests |
| AC-12 | Synthetic tariffs are labelled SYNTHETIC_DEMO and surfaced to the user | `tariff_verification` field + UI warning |

## 3. API contract

```
POST /api/v1/charges/explain
Content-Type: application/json

{ "message": "<deduction notification>", "language": "en" }
  -- OR --
{ "manual_input": { "operator", "service_type", "currency",
                    "charged_amount", "usage_quantity", "usage_unit",
                    "transaction_amount", "transaction_type",
                    "transaction_date" },
  "language": "en" }
```

Response (all financial fields nullable when unknown):

```
{ "status", "operator", "service_type", "currency",
  "actual_charge", "expected_charge", "difference",
  "calculation_breakdown": [{ "label", "amount" }],
  "tariff_source", "tariff_effective_date", "tariff_verification",
  "missing_information": [...], "explanation",
  "recommended_actions": [...], "complaint_draft",
  "analysis_source": "LIVE_AI" | "MANUAL_INPUT" | "FALLBACK",
  "extracted_input": {...},   // for user review/correction
  "model", "latency_ms", "disclaimer" }
```

Status codes: 200 (any analysis status), 400 (invalid amounts),
422 (schema violations), 429 (rate limit, with Retry-After),
409 (duplicate submission), 503 (concurrency limit), 500 (sanitized).

## 4. Calculation method

For an applicable tariff T (operator + service + currency, active on the
transaction date):

```
subtotal = T.fixed_fee
         + T.rate × usage_quantity          (per-unit tariffs)
         + transaction_amount × T.percentage_fee / 100
         + tier_charge(transaction_amount)  (tiered tariffs)
subtotal = max(subtotal, T.minimum_charge)  (if defined)
subtotal = min(subtotal, T.maximum_charge)  (if defined)
expected = round(subtotal, T.rounding_rule)
```

Comparison: `difference = actual − expected`, quantized to 2 decimals.
`|difference| ≤ 0.005` (half of the smallest cent) → VERIFIED_CHARGE,
otherwise POTENTIAL_DISCREPANCY.

Rounding rules take the form `MODE_DECIMALS` — `UP_2`, `DOWN_2`,
`HALF_UP_2` — applied via `Decimal.quantize`.

## 5. CAIMEx integration

- Versioned prompt (`charge_prompts.py` v1.0.0) extracts operator, service,
  charged amount, currency, usage, transaction details — null when not
  established. The AI never calculates.
- A `lookup_expected_charge` tool is offered to tool-capable models; its
  executor runs the deterministic engine and returns authoritative values.
  The API layer re-runs the engine itself regardless.
- On extraction failure or missing API key: FALLBACK with
  INSUFFICIENT_INFORMATION; manual input remains available (no AI involved).
- Messages are redacted before transmission; billing notifications are
  treated as untrusted data; injection attempts are flagged, never obeyed.

## 6. Security requirements (inherited + extended)

- Reuse of the Phase 7 stack: per-client/global/concurrent rate limits,
  request body size limit, security headers, CORS lockdown, sanitized
  errors, duplicate-submission detection, metrics (no message content).
- Numeric input validation at the schema boundary: non-negative, finite,
  ≤ 4 decimal places, supported currencies only.
- The complaint draft contains no unverified contact information and no
  9+ digit runs (phone-number shaped).
- Financial results are computed and returned only by the Python engine.

## 7. Out of scope (by design)

- Charge Explainer for real operator tariffs (requires independently
  verified entries — see TARIFFS.md).
- Automatic complaint submission.
- Currency conversion.
- Persistent storage of billing data or customer messages.
