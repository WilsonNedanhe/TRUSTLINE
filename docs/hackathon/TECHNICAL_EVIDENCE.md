# TrustLine — Technical Evidence

This document consolidates verified technical evidence for the hackathon
submission. All measurements are from actual test runs or the live
evaluation on 2026-12-04.

---

## System architecture

```
┌──────────────────────────────────────────────────────────────┐
│  User browser                                                │
│  React SPA (TypeScript, Vite, Tailwind CSS v4)              │
│  i18n: en / sn / nd (localStorage preference only)          │
└──────────────────────┬───────────────────────────────────────┘
                       │  HTTPS (Render TLS termination)
┌──────────────────────▼───────────────────────────────────────┐
│  Docker container (python:3.13-slim, non-root user)          │
│                                                              │
│  FastAPI 0.165.1 / Uvicorn 0.32.1                           │
│                                                              │
│  Routes:                                                     │
│  POST /api/v1/scam/analyze      ← Scam Checker              │
│  POST /api/v1/charges/explain   ← Charge Explainer          │
│  POST /api/v1/scam/extract-image (DISABLED)                 │
│  GET  /api/health                                            │
│  GET  /*  → SPA index.html (history-mode routing)           │
│                                                              │
│  Security middleware:                                        │
│  • SecurityHeadersMiddleware                                 │
│  • RequestSizeLimitMiddleware                                │
│  • CORSMiddleware                                            │
│                                                              │
│  Per-request pipeline:                                       │
│  Redaction → Injection detection → CAIMEx → Sanitizer       │
│  → Grounding → Validation → Response                         │
└──────────────────────┬───────────────────────────────────────┘
                       │  HTTPS (api.caimex.ai/v1)
┌──────────────────────▼───────────────────────────────────────┐
│  CAIMEx API                                                  │
│  Model returned in live eval: deepseek-v4-flash              │
│  Configured as: caimex/auto                                 │
└──────────────────────────────────────────────────────────────┘
```

---

## Model identifiers

| Setting | Value |
|---|---|
| `CAIMEX_MODEL` default | `caimex/auto` |
| Actual model (returned in live eval) | `deepseek-v4-flash` |
| Scam prompt version | `2.0.0` |
| Charge extraction prompt version | `1.1.0` |

---

## Prompt versions

| Prompt constant | File | Version |
|---|---|---|
| `SCAM_DETECTION_PROMPT_VERSION` | `app/core/prompts.py` | 2.0.0 |
| `CHARGE_EXTRACTION_PROMPT_VERSION` | `app/core/charge_prompts.py` | 1.1.0 |

---

## Security mechanisms (all implemented in Python backend)

| Mechanism | Location | Evidence |
|---|---|---|
| PII redaction | `app/core/redaction.py` | 15/15 security checks; outbound payload inspected |
| Injection detection | `app/core/security.py` | 20+ patterns en/sn/nd; `injection_attempt_detected` field |
| AI output sanitizer | `app/core/sanitizer.py` | Phone/URL removal verified in security eval |
| Red-flag grounding | `app/core/grounding.py` | Stem-match validation against sanitized message |
| Rate limiting | `app/core/rate_limit.py` | 429 + Retry-After confirmed in security eval |
| Fallback neutrality | `app/services/scam_analyzer.py` | Defense-in-depth guard; never LIKELY_GENUINE from fallback |
| Verdict consistency | `app/services/scam_analyzer.py` | SCAM+LOW → MEDIUM auto-corrected |
| Response headers | `app/main.py` | X-Frame-Options, CSP, X-Content-Type-Options etc. |

---

## Financial calculation engine

| Property | Value |
|---|---|
| Arithmetic type | `decimal.Decimal` throughout |
| Float usage | None — no float arithmetic in charge calculations |
| Charge types | Fixed fee, per-unit rate, percentage, tiered |
| Rounding modes | UP_2, DOWN_2, HALF_UP_2 |
| Min/max constraints | Supported |
| Currency conversion | Never performed |
| Reference verification | 24/24 hand-computed cases match |
| Tariff status | 11 SYNTHETIC_DEMO entries; zero VERIFIED operator tariffs |

### Hand-verified calculation example

> Tariff: EcoCash send_money, USD, tier ≤$50 → USD 0.50 (synthetic)  
> Input: transaction_amount = $25.00  
> Calculation: tier_charge($25) = $0.50 (from tier table, rounds UP_2)  
> Engine output: expected_charge = "0.50"  
> Actual deduction in test: "0.50"  
> Result: VERIFIED_CHARGE, difference = "0.00"  
> This matches the hand-computed reference ✓

---

## Redaction evidence

The following redaction categories were verified by inspecting the
actual payloads sent to CAIMEx in the security evaluation:

| Data type | Verified | Limitation |
|---|---|---|
| Zimbabwean phone numbers | ✅ | Standard formats |
| International phone numbers | ✅ | E.164 |
| Email addresses | ✅ | Standard format |
| PINs (keyword-adjacent) | ✅ | e.g. "PIN is 4821" |
| OTPs (keyword-adjacent) | ✅ | e.g. "OTP: 938271" |
| Bank account numbers | ✅ | Keyword-adjacent |
| Payment card numbers | ✅ | 13-19 digit runs |
| National IDs | ✅ | ZW format XX-XXXXXX-X-XX |
| Spaced-digit numbers | ⚠ | Best-effort — not guaranteed |

---

## Deployment

| Item | Value |
|---|---|
| Docker base image | `python:3.13-slim` |
| Container user | `appuser` (UID 1001, non-root) |
| `CAIMEX_API_KEY` in image | ❌ Not included — runtime only |
| Health check path | `GET /api/health` |
| OpenAPI in production | Disabled (returns 404) |
| Git tag | `v1.0.0-rc.1` |
| Commit | `d7b4f37` |

---

## Test infrastructure

| Component | Count | Location |
|---|---|---|
| Backend test files | 13 | `tests/` |
| Frontend test files | 8 | `frontend/src/test/` |
| Backend tests (automated) | 247 passed / 7 skipped | pytest |
| Frontend tests | 96 passed | Vitest |
| Evaluation dataset | 100 synthetic messages | `evaluation/dataset.json` |
| Security checks | 15/15 pass | `evaluation/security_results.json` |
| Charge references | 24/24 pass | `evaluation/charge_reference_results.json` |
