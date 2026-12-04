# TrustLine — Feature Status (Phase 13 audit)

**Date**: 2026-12-04  **Tag**: v1.0.0-rc.1

Every entry below reflects the actual implemented state of the codebase.
Features listed as DISABLED or NOT_IMPLEMENTED are not presented to users
as working functionality.

---

## Core features

| Feature | Status | Notes |
|---|---|---|
| **Scam Checker** | IMPLEMENTED | POST `/api/v1/scam/analyze`; four verdicts, three risk levels |
| **Charge Explainer** | IMPLEMENTED | POST `/api/v1/charges/explain`; manual + message mode |
| **Screenshot analysis** | DISABLED | Code present; `SCREENSHOT_ENABLED=false`; requires policy review |
| **English support (en)** | IMPLEMENTED | Full interface and AI responses |
| **Shona support (sn)** | PARTIAL | Interface translated; AI responses in Shona via CAIMEx; **all translations machine-generated, unreviewed by a competent human speaker** |
| **Ndebele support (nd)** | PARTIAL | Same status as Shona |
| **Language persistence** | IMPLEMENTED | `localStorage` keyed to `trustline.language`; messages never persisted |

---

## CAIMEx integration

| Feature | Status | Notes |
|---|---|---|
| **Live inference (scam)** | IMPLEMENTED | AsyncOpenAI → `api.caimex.ai/v1`; model `caimex/auto` → returned `deepseek-v4-flash` in live eval |
| **Live inference (charge extraction)** | IMPLEMENTED | Same client; structured JSON extraction with Pydantic validation |
| **Tool calling** | IMPLEMENTED | `lookup_expected_charge` tool offered to the model; backend executes it; model optionally calls it for explanation context |
| **CAIMEx guardrails** | NOT_IMPLEMENTED | No TrustLine-configured guardrail policy applied at the CAIMEx layer; application-level guardrails (redaction, injection detection) are implemented in Python |
| **CAIMEx data policies** | NOT_VERIFIED | Retention period, training use, and hosting location have not been independently confirmed; demo uses synthetic messages until verified |
| **Model routing / fallback** | PARTIAL | `caimex/auto` routing is handled by CAIMEx; TrustLine implements application-side fallback (UNCERTAIN) on any failure |
| **Observability** | IMPLEMENTED | In-process metrics: live/fallback counts, latency, tokens; `/api/health` endpoint; model ID and latency per response |

---

## Security mechanisms

| Feature | Status | Notes |
|---|---|---|
| **PII redaction (outbound)** | IMPLEMENTED | Phones, emails, PINs/OTPs, IDs, cards, accounts removed before transmission; **best-effort — atypical formatting may not be caught** |
| **Prompt-injection detection** | IMPLEMENTED | 20+ patterns in en/sn/nd; flags but does not block; **not absolute** |
| **AI output sanitizer** | IMPLEMENTED | Strips invented phone numbers and URLs from every AI response field |
| **Red-flag grounding** | IMPLEMENTED | Flags validated against sanitized message text; ungrounded flags removed |
| **Rate limiting** | IMPLEMENTED | 10 req/min per client, 100 global, 5 concurrent; **in-memory only — resets on restart** |
| **Request size limits** | IMPLEMENTED | 16 KB (API), 5 MB (screenshot upload) |
| **Security headers** | IMPLEMENTED | X-Frame-Options, X-Content-Type-Options, Referrer-Policy, XSS-Protection; full CSP in production |
| **Cache-Control: no-store** | IMPLEMENTED | Applied to all `/api` responses |
| **Duplicate submission guard** | IMPLEMENTED | SHA-256 hash cache per client; 409 on re-submit |
| **Fallback neutrality** | IMPLEMENTED | Fallback is always UNCERTAIN; `LIKELY_GENUINE` can never emerge from a fallback |
| **Verdict/risk consistency** | IMPLEMENTED | SCAM + LOW/UNKNOWN risk auto-corrected; LIKELY_GENUINE + HIGH risk auto-corrected |

---

## Deployment

| Feature | Status | Notes |
|---|---|---|
| **Dockerfile** | IMPLEMENTED | Multi-stage; non-root user; `PORT` env var support |
| **render.yaml** | IMPLEMENTED | Render web service config; health check path set |
| **Single-origin SPA serving** | IMPLEMENTED | FastAPI serves compiled frontend + SPA fallback for history routing |
| **HTTPS** | IMPLEMENTED (via platform) | Terminated by Render/host; app itself is HTTP |
| **OpenAPI docs disabled in prod** | IMPLEMENTED | `/docs`, `/redoc`, `/openapi.json` return 404 when `APP_ENV=production` |
| **No secrets in Docker image** | VERIFIED | `.dockerignore` excludes `.env`; no secrets in Dockerfile ARGs |

---

## Financial calculation

| Feature | Status | Notes |
|---|---|---|
| **Decimal arithmetic engine** | IMPLEMENTED | `decimal.Decimal` throughout; no floats |
| **Fixed / per-unit / percentage / tiered fees** | IMPLEMENTED | All four charge types supported |
| **Min / max constraints, rounding** | IMPLEMENTED | `UP_2`, `DOWN_2`, `HALF_UP_2` modes |
| **Verified operator tariffs** | NOT_IMPLEMENTED | Registry contains 11 `SYNTHETIC_DEMO` entries only; no real Econet, EcoCash, NetOne, or Telecel tariff verified |
| **AI cannot override financial results** | IMPLEMENTED | Backend recomputes after every AI extraction; AI explanation is advisory only |

---

## Evaluation infrastructure

| Feature | Status | Notes |
|---|---|---|
| **Independent dataset (100 synthetic messages)** | IMPLEMENTED | `evaluation/dataset.json` |
| **Live evaluation runner** | IMPLEMENTED | Pacing, checkpointing, budget limits, explicit activation flag |
| **Phase 11 live results** | MEASURED | 100 live responses, 0 fallbacks; F1 0.9265 on synthetic data |
| **Security evaluation (15 checks)** | IMPLEMENTED | 15/15 pass |
| **Charge reference verification (24 cases)** | IMPLEMENTED | 24/24 pass against hand-computed values |
| **Vision evaluation** | PARTIAL | 6/6 offline; live OCR NOT_RUN (no vision model configured) |
| **Human translation review** | NOT_DONE | Worksheets created; all rows PENDING_HUMAN_VALIDATION |
