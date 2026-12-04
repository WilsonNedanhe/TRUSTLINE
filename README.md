<<<<<<< HEAD
# TrustLine

**AI-powered fraud detection and charge transparency for Zimbabwean mobile users.**

Built for the **Econet E-Novate Hackathon 2026**.

---

## Problem statement

Zimbabwean mobile money users face two persistent problems:

1. **Scams**: fraudulent SMS and mobile-money messages that impersonate
   operators, threaten account suspension, request PINs/OTPs, or
   announce fake prizes.
2. **Mysterious charges**: deductions that users cannot explain and
   cannot easily verify against published tariffs.

TrustLine addresses both by combining AI-powered analysis with a
deterministic, Decimal-arithmetic calculation engine — the AI
communicates; the numbers are always computed by the backend.

---

## Features

| Feature | Status |
|---|---|
| Scam Checker — instant SCAM / LIKELY SCAM / UNCERTAIN / LIKELY GENUINE verdict | ✅ Live |
| Charge Explainer — deterministic tariff comparison | ✅ Live (synthetic tariffs) |
| English, Shona and Ndebele support | ✅ Live (translations unreviewed) |
| Screenshot analysis (extract text from images) | 🔒 Disabled — requires policy review |
| Rate limiting (10 req/min, 429 with Retry-After) | ✅ |
| PII redaction before AI transmission | ✅ Best-effort |
| Prompt-injection protection | ✅ Best-effort |
| Fallback safety guidance when AI is unavailable | ✅ |

---

## Architecture

```
Browser
  │
  ▼
Render / HTTPS
  │
  ▼
Docker container
  ├── FastAPI (port $PORT)
  │     ├── /api/v1/scam/analyze     ← Scam Checker
  │     ├── /api/v1/charges/explain  ← Charge Explainer
  │     ├── /api/v1/scam/extract-image (disabled)
  │     └── /api/health
  │
  └── Compiled React SPA (served via FileResponse / StaticFiles)
        └── All non-API paths → index.html (SPA routing)

CAIMEx inference (external)
  └── api.caimex.ai/v1  ← Scam analysis + billing extraction
```

Redaction and injection detection run **before** the message reaches
CAIMEx. Financial calculations run **independently** of the AI response.

---

## Technology stack

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript 5, Vite 8, Tailwind CSS v4 |
| Backend | Python 3.13, FastAPI 0.165, Uvicorn 0.32 |
| AI inference | CAIMEx (DeepSeek model via OpenAI-compatible API) |
| Financial arithmetic | Python `decimal.Decimal` (never `float`) |
| Containerisation | Docker (multi-stage build) |
| Hosting | Render (or any Docker-compatible PaaS) |

---

## CAIMEx integration

TrustLine connects to CAIMEx at `https://api.caimex.ai/v1` using the
OpenAI-compatible Python SDK. Requests include:

- A versioned system prompt with hard-coded safety rules.
- The user's message after PII redaction.
- A language instruction (en / sn / nd).

The backend validates the response language, checks for JSON
well-formedness, and applies a consistency guard before returning the
result. On any failure the response is a safe UNCERTAIN fallback; the
AI never supplies financial amounts.

---

## Installation

### Prerequisites
- Python 3.13
- Node.js 20
- A CAIMEx API key

### Local development

```bash
# 1. Clone
git clone https://github.com/PLACEHOLDER/trustline
cd trustline

# 2. Backend
python -m venv .venv
.venv/Scripts/activate   # Windows
pip install -r requirements.txt
cp .env.example .env     # then edit .env with your API key

# 3. Frontend
cd frontend
npm ci
npm run dev              # Vite dev server on http://localhost:5173

# 4. API server (in a separate terminal)
cd ..
uvicorn app.main:app --reload --port 8000
```

### Local Docker (production mode)

```bash
docker build -t trustline:dev .
docker run -p 8000:8000 \
  -e CAIMEX_API_KEY=your_key \
  -e APP_ENV=production \
  -e CORS_ORIGINS=http://localhost:8000 \
  trustline:dev
# Open http://localhost:8000
```

---

## Environment variables

See [.env.example](.env.example) for the full reference. Critical
variables:

| Variable | Required | Description |
|---|---|---|
| `CAIMEX_API_KEY` | Yes | Your CAIMEx API key — never commit |
| `APP_ENV` | Yes | `development` or `production` |
| `CORS_ORIGINS` | Yes | Comma-separated allowed origins |
| `CAIMEX_BASE_URL` | No | Defaults to `https://api.caimex.ai/v1` |

---

## Testing

```bash
# Backend (247 tests, 7 live-gated)
python -m pytest tests/ -q

# Frontend (96 tests)
cd frontend && npm test -- --run

# Frontend build
cd frontend && npm run build

# Dependency audit
pip-audit --skip-editable   # 0 known vulnerabilities
npm audit                   # 0 vulnerabilities
```

---

## Deployment

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full instructions.
Quick summary:

```bash
docker build -t trustline .
# Push to your registry, deploy to Render, set env vars in dashboard
```

---

## Evaluation results (Phase 11, 2026-12-04)

| Metric | Value |
|---|---|
| Dataset | 100 synthetic messages |
| Live responses | 100 / 100 |
| Acceptable-set accuracy | 88% |
| F1 (scam detection) | 0.927 |
| Precision | 1.000 |
| Recall | 0.863 |
| False-positive rate | 0.000 |
| Mean inference latency | 7.5 s |
| p95 latency | 13.6 s |

**These results are on synthetic messages only and do not represent
real-world accuracy.**

---

## Security measures

- PII redaction (best-effort) before every AI call
- Prompt-injection detection in en / sn / nd
- Output sanitizer (removes invented phone numbers / URLs)
- Rate limiting: 10 req/min per client, 100 global
- Security headers on every response
- `Cache-Control: no-store` on all API responses
- Sensitive API not cached by browser or proxy
- OpenAPI docs disabled in production

See [docs/SECURITY.md](docs/SECURITY.md) for the full security guide.

---

## Known limitations

- Redaction is pattern-based and best-effort
- All Shona/Ndebele copy is machine-generated and unreviewed
- Charge Explainer uses synthetic demonstration tariffs only
- In-memory rate limiting not shared across horizontal instances
- Screenshot analysis disabled (requires policy review)
- CAIMEx data retention / hosting location not independently verified

See [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) for the
complete list.

---

## Team

*Add team member names and roles here before submission.*

---

## AI-assisted development disclosure

TrustLine was developed with AI-assisted coding tools. All code has been
reviewed; test results, evaluation metrics, and security findings
reported here are actual measured values, not AI-generated summaries.
Financial calculations use deterministic Python `Decimal` arithmetic
independent of any AI model.
=======
# TRUSTLINE
TrustLine is an AI-powered assistant that protects Zimbabwean mobile users from scams, explains confusing charges and provides safe guidance in English, Shona and Ndebele.
>>>>>>> 1a5636c258326742935185005a5c1a2ef0a23496
