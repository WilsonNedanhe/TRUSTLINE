# TrustLine — Security Guide

## Production security measures

### Transport
- HTTPS is terminated by the hosting platform (Render, etc.) before it
  reaches the container. Never expose the container directly to the
  internet over HTTP.

### Response headers (applied to every response)
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `X-XSS-Protection: 1; mode=block`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Cache-Control: no-store` on all `/api` responses
- Full `Content-Security-Policy` in production (`APP_ENV=production`)

### CORS
- Configure `CORS_ORIGINS` to your production domain. Never use `*`.

### Rate limiting
- Per-client: 10 req/min (configurable via `RATE_LIMIT_RPM`)
- Global: 100 req/min (`RATE_LIMIT_GLOBAL_RPM`)
- Concurrent inferences: 5 per client (`RATE_LIMIT_CONCURRENT`)
- **Limitation**: in-memory — not shared across workers or restarts.

### Input validation
- Request body limit: 16 KB (API), 5 MB (screenshot upload)
- Explicit message length cap: 2 000 characters
- Numeric inputs validated (non-negative, finite, ≤ 4 decimal places)
- Language whitelist: `en`, `sn`, `nd`

### Redaction
- Phone numbers, email addresses, PINs/OTPs, national IDs, payment
  cards, and account numbers are redacted before transmission to CAIMEx.
- **Best-effort only** — atypical formatting (e.g. spaced digits) may
  not be caught.

### Prompt-injection protection
- 20+ injection patterns in English, Shona and Ndebele are detected.
- Injected text never forces a verdict; a wrong-language AI response
  triggers fallback rather than surfacing.
- **Not absolute** — novel adversarial inputs may evade detection.

### Output sanitization
- AI-generated phone numbers and URLs are stripped before responses
  reach users.
- Red flags are grounded in the sanitized message text.

### Credentials
- `CAIMEX_API_KEY` is loaded only from environment variables and never
  logged or included in API responses.
- OpenAPI docs and `/redoc` are disabled in production.

### Screenshot analysis
- Disabled by default (`SCREENSHOT_ENABLED=false`).
- Requires a workspace policy review before enabling.

## Known limitations

- In-memory rate limiting not shared across horizontal instances.
- Redaction is best-effort (pattern-based).
- Prompt-injection detection not absolute.
- All Shona and Ndebele copy is machine-generated and unreviewed.
- No user authentication; anyone with the URL can submit (rate-limited).
- CAIMEx data retention and inference hosting location: **not
  independently verified** — consult the CAIMEx dashboard and T&Cs.
- Synthetic tariffs only in the Charge Explainer; not real operator
  rates.
