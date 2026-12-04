# TrustLine Changelog

All notable changes are documented here.

## [1.0.0-rc.1] — 2026-12-04 (Release candidate)

### New in this release
- Phase 12: production build config (Dockerfile, .dockerignore,
  render.yaml, single-origin SPA serving)
- Security dependency updates: starlette 0.41.3 → 1.10.0 (via
  fastapi 0.165.1), python-dotenv 1.0.1 → 1.2.2, pytest 8.3.4 → 9.0.3
- `Cache-Control: no-store` header on all `/api` responses
- OpenAPI / Redoc disabled in production
- APP_VERSION constant (1.0.0-rc.1) in main.py and health response
- Starlette deprecated constant renames (413, 422)
- docs/DEPLOYMENT.md, docs/SECURITY.md, docs/RELEASE_CHECKLIST.md,
  docs/KNOWN_LIMITATIONS.md, CHANGELOG.md, README.md

### Phase 11 (Performance Evaluation)
- 100-message independent evaluation dataset
- Live evaluation runner with pacing, checkpointing, and budgets
- Security evaluation harness (15/15 checks pass)
- Charge Explainer independent reference verification (24/24)
- Phase 11 bug fix: expected charge returned even when actual is absent

### Phase 10 (Multilingual)
- i18n system (en / sn / nd), locale JSON files
- Multilingual CAIMEx prompts with language-mismatch rejection
- Multilingual fallback safety copy
- Translation review dataset and worksheets (all UNREVIEWED)

### Phase 9 (Screenshot Analysis)
- Screenshot upload endpoint (`/api/v1/scam/extract-image`)
- Disabled by default (`SCREENSHOT_ENABLED=false`)
- EXIF/metadata stripping, pixel-limit, format validation

### Phase 8 (Charge Explainer)
- Deterministic Decimal calculation engine
- Synthetic tariff registry (11 entries, all SYNTHETIC_DEMO)
- CAIMEx extraction with tool-calling support
- Polite complaint draft generator
- POST /api/v1/charges/explain

### Phase 7 (Security Hardening)
- Per-client, global, and concurrent rate limiting
- Enhanced PII redaction (phones, emails, IDs, cards, PINs/OTPs)
- Prompt-injection detection (20+ patterns, en/sn/nd)
- AI response sanitizer (strips invented phones/URLs)
- Red-flag grounding against sanitized message
- Observability metrics endpoint
- Security headers middleware

### Phase 6 (Frontend)
- React / TypeScript / Vite / Tailwind CSS v4
- Scam Checker, Verdict Card, Message Highlights
- Landing page, Charge Explainer, Screenshot Upload components

### Phase 4 (Scam Analyzer)
- FastAPI backend with async CAIMEx integration
- Versioned system prompt, fallback responses
- Redaction, injection detection, consistency validation
