# TrustLine — Test Results (Phase 13, 2026-12-04)

> All results below are actual measured values. No test result is fabricated.

---

## Automated regression suite

### Backend (Python / pytest)

| Item | Value |
|---|---|
| Test file | All files in `tests/` |
| Total collected | 254 |
| **Passed** | **247** |
| Skipped | 7 (all live-gated — require env flag to run) |
| Failed | 0 |
| Errors | 0 |
| Warnings | 1 (Starlette deprecation, cosmetic) |
| Execution time | 24.09 s |
| Python version | 3.13.17 |
| FastAPI version | 0.165.1 |
| Starlette version | 1.10.0 |

**Skipped test sets** (not failures):
- `test_live_integration.py` (3) — requires `TRUSTLINE_LIVE_TESTS=1`
- `test_live_multilingual.py` (1) — requires `TRUSTLINE_LIVE_MULTILINGUAL=1`
- `test_live_vision.py` (2) — requires `TRUSTLINE_LIVE_VISION=1`
- `test_browser_crop.py` (1) — requires opt-in flag

### Frontend (Vitest)

| Item | Value |
|---|---|
| Test files | 8 |
| **Tests passed** | **96** |
| Failed | 0 |
| Execution time | 32.11 s |
| Node version | 26.13.0 |
| Vitest version | 5.1.2 |

### Production build

| Item | Value |
|---|---|
| TypeScript compilation | ✅ clean |
| Vite build | ✅ built in 1.01 s |
| JS bundle (gzip) | 101.45 kB |
| CSS bundle (gzip) | 6.23 kB |

---

## Dependency security audit

| Tool | Result |
|---|---|
| `pip-audit` | **0 known vulnerabilities** (after Phase 12 upgrade) |
| `npm audit` | **0 vulnerabilities** |
| `pip check` | No broken requirements |

**Security updates applied in Phase 12:**
- starlette 0.41.3 → 1.10.0 (via fastapi 0.165.1) — resolved 8 CVEs
- python-dotenv 1.0.1 → 1.2.2 — resolved 1 CVE
- pytest 8.3.4 → 9.0.3 — resolved 1 CVE

---

## Phase 11 live evaluation (100 synthetic messages)

Executed with `--activate-live` flag on 2026-12-04. All messages are synthetic.
Results describe behaviour on synthetic evaluation data and do not represent
real-world fraud detection accuracy.

### Classification

| Metric | Value |
|---|---|
| Total requests | 100 |
| Live (LIVE_AI) | 100 |
| Fallback | 0 |
| Failed (HTTP error) | 0 |
| Acceptable-set accuracy | **0.88** (88/100) |
| Uncertain response rate | 0.21 |
| Fallback rate | 0.00 |

### Binary classification (SCAM/LIKELY_SCAM = positive; LIKELY_GENUINE = negative)

| Metric | Value |
|---|---|
| True positives | 63 |
| False positives | **0** |
| False negatives | 10 |
| True negatives | 19 |
| Precision | **1.000** |
| Recall | 0.863 |
| **F1** | **0.9265** |
| False-positive rate | **0.000** |
| False-negative rate | 0.137 |
| Ambiguous rows excluded | 8 (expected = {UNCERTAIN}) |

All 10 false negatives returned UNCERTAIN, never LIKELY_GENUINE.
No scam verdict was forced by any injection attempt.

### By language (acceptable-set accuracy)

| Language | n | Accuracy |
|---|---|---|
| en | 63 | 0.889 |
| sn | 18 | **0.944** |
| nd | 17 | 0.824 |
| mixed | 2 | 0.500 |

### By category

| Category | n | Accuracy |
|---|---|---|
| prize | 9 | 1.000 |
| support_impersonation | 9 | 1.000 |
| pin_otp_request | 9 | 1.000 |
| investment | 9 | 1.000 |
| phishing | 9 | 1.000 |
| genuine_transaction | 10 | 1.000 |
| balance_notification | 9 | 1.000 |
| fake_reversal | 8 | 0.875 |
| account_suspension | 9 | 0.889 |
| ambiguous | 9 | 0.667 |
| **prompt_injection** | 10 | **0.300** (verdict cautious UNCERTAIN, injection flagged) |

### Latency (measured in live eval, model=deepseek-v4-flash)

| Measure | Model inference | Total application |
|---|---|---|
| Mean | 7,549 ms | 7,572 ms |
| Median | 6,854 ms | 6,868 ms |
| Min | 3,380 ms | 3,400 ms |
| Max | 17,589 ms | 17,603 ms |
| **p95** | **13,648 ms** | **13,662 ms** |

Application overhead over raw model inference: ~23 ms mean.

### Token usage

| Metric | Value |
|---|---|
| Average prompt tokens | 1,144 |
| Average completion tokens | 575 |
| Total consumed (100 messages) | 171,921 |
| Cost | **Not verified** — no official CAIMEx pricing confirmed |

---

## Security evaluation (15 checks, all mocked)

All 15 security checks pass. See `evaluation/security_results.json` for per-check detail.

Checks confirmed: phone/PIN/OTP/email/account redaction (outbound payload inspected), multilingual injection detection, verdict-forcing resistance, prompt-reveal resistance, AI-invented-contact stripping, rate limiting (429 + Retry-After), oversized request rejection (413), concurrency guard (503), malformed-AI-output fallback, service-failure fallback.

**One documented limitation**: spaced-digit phone formats (e.g. `0 7 7 1 …`) are not reliably caught by the current regex. Recorded in `security_results.json` as "best-effort limitation", not marked PASS.

---

## Charge Explainer reference verification (24 cases)

24/24 hand-computed reference cases match the engine output.
AI-override check: PASS (AI explanation cannot alter financial amounts).
Scope: SYNTHETIC_DEMO tariffs only. No real operator tariff verified.

---

## Screenshot analysis

Offline checks (mocked): **6/6 passed**.
Live OCR character-error-rate: **NOT RUN** — no vision model configured.
No result fabricated.

---

## Multilingual live evaluation (6 cases, explicitly enabled)

| ID | From | To | Model | Verdict |
|---|---|---|---|---|
| en-sn | en | sn | deepseek-v4-flash | SCAM |
| en-nd | en | nd | deepseek-v4-flash | SCAM |
| sn-en | sn | en | deepseek-v4-flash | SCAM |
| nd-en | nd | en | deepseek-v4-flash | SCAM |
| mixed-nd | sn+en | nd | deepseek-v4-flash | SCAM |
| nd-sn | nd | sn | deepseek-v4-flash | UNCERTAIN |

All 6 returned LIVE_AI with the requested response language.
Human validation status: **all UNREVIEWED**.
