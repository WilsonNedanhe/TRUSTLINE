# TrustLine v1.0.0-rc.1 — Final Release Checklist

---

## Code and tests

- [x] Backend tests: 247 passed, 7 skipped (live-gated), 0 failed
- [x] Frontend tests: 96 passed, 0 failed
- [x] Production build: `npm run build` succeeds, 0 TypeScript errors
- [x] `pip check`: no broken requirements
- [x] `pip-audit`: 0 known vulnerabilities
- [x] `npm audit`: 0 vulnerabilities
- [x] Git tag: `v1.0.0-rc.1` on commit `d7b4f37`

---

## Security — credentials

- [x] `.env` is in `.gitignore` and absent from git history
- [x] `CAIMEX_API_KEY` does not appear in any committed file
- [x] `.dockerignore` excludes `.env` and `.env.*`
- [x] Dockerfile contains no `ARG` or `ENV` with real credentials
- [x] Frontend build contains no backend secrets (Vite has no access to backend env)
- [x] OpenAPI (`/docs`, `/redoc`) disabled when `APP_ENV=production`
- [x] `GET /api/health` returns no credentials or sensitive config

---

## Security — application behaviour

- [x] PII redacted before CAIMEx transmission (verified by security eval)
- [x] Injection detection covers en/sn/nd (security eval pass)
- [x] Fallback responses never carry LIKELY_GENUINE
- [x] AI output sanitizer removes invented phones/URLs
- [x] Rate limiting: 429 with Retry-After confirmed
- [x] Request size limit: 413 confirmed
- [x] Security headers present (X-Frame-Options, CSP, X-Content-Type-Options)
- [x] `Cache-Control: no-store` on all `/api` responses

---

## Privacy claims

- [x] UI says "best-effort redaction" — no claim of complete protection
- [x] Disclaimer: "not a substitute for professional advice"
- [x] Translations labelled as machine-generated where visible
- [x] Charge results labelled "SYNTHETIC_DEMO" (no genuine tariff claim)
- [x] VERIFIED_CHARGE label includes caveat in disclaimer
- [x] CAIMEx data policies: not claimed, demo uses synthetic messages

---

## Documentation

- [x] `docs/hackathon/PROJECT_SUMMARY.md`
- [x] `docs/hackathon/DEMO_GUIDE.md`
- [x] `docs/hackathon/TECHNICAL_EVIDENCE.md`
- [x] `docs/hackathon/CAIMEX_INTEGRATION.md`
- [x] `docs/hackathon/TEST_RESULTS.md`
- [x] `docs/hackathon/JUDGES_FAQ.md`
- [x] `docs/hackathon/DEVPOST_SUBMISSION.md`
- [x] `docs/hackathon/FEATURE_STATUS.md`
- [x] `docs/hackathon/TEAM_CONTRIBUTIONS.md`
- [x] `docs/hackathon/RELEASE_CHECKLIST.md` (this file)
- [x] `README.md` updated
- [x] `CHANGELOG.md` updated

---

## Still needed before submission

- [ ] Team names added to `TEAM_CONTRIBUTIONS.md`
- [ ] Repository URL added to `DEVPOST_SUBMISSION.md`
- [ ] Demo URL added to `DEVPOST_SUBMISSION.md`
- [ ] `git push origin main --tags` to push release to GitHub
- [ ] Render deployment verified live (health check returns 200)
- [ ] HTTPS confirmed (padlock in browser)
- [ ] Final browser console check (no critical errors)
- [ ] Demo run-through with synthetic messages (see `DEMO_GUIDE.md`)

---

## Known blockers for general public release (not blocking hackathon demo)

- [ ] Real operator tariff data verified and added to registry
- [ ] Human review of Shona and Ndebele translations
- [ ] Screenshot analysis policy review and vision model configuration
- [ ] CAIMEx data retention and training-use policy confirmed
- [ ] Redis-backed rate limiting for multi-instance deployments
- [ ] User authentication (if needed beyond hackathon)
