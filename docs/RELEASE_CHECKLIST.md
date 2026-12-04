# TrustLine v1.0.0-rc.1 — Release Checklist

## Pre-deploy

- [ ] All backend tests pass: `python -m pytest tests/ --tb=short -q`
- [ ] All frontend tests pass: `cd frontend && npm test -- --run`
- [ ] Frontend production build succeeds: `cd frontend && npm run build`
- [ ] `pip check` returns no broken requirements
- [ ] `pip-audit` returns no known vulnerabilities
- [ ] `npm audit` returns 0 vulnerabilities
- [ ] `.env` is NOT tracked by git: `git status .env` returns nothing
- [ ] No `CAIMEX_API_KEY` or other secret appears in git history
- [ ] `APP_ENV=production` set in hosting dashboard
- [ ] `APP_DEBUG=false` set in hosting dashboard
- [ ] `CORS_ORIGINS` set to production domain (not `*`)
- [ ] `SCREENSHOT_ENABLED=false` (unless vision has been reviewed)
- [ ] Health endpoint responds: `GET /api/health`
- [ ] OpenAPI docs disabled: `GET /docs` returns 404

## Post-deploy smoke tests

- [ ] Landing page loads at root `/`
- [ ] Navigation: Home → Scam Checker → Charge Explainer
- [ ] Browser refresh on `/checker` returns the SPA, not 404
- [ ] Scam Checker: submit synthetic scam message → verdict appears
- [ ] Scam Checker: select Shona / Ndebele → explanation language changes
- [ ] Charge Explainer: manual input → expected charge calculated
- [ ] Fallback message shows when API key is unset
- [ ] Rate limit 429 fires after 11 rapid requests (dev environment)
- [ ] `HTTPS` is active (padlock visible in browser)
- [ ] Browser console: no critical errors
- [ ] `window.ENV` / source code: no `CAIMEX_API_KEY` present

## Roll back if

- Any backend test fails
- `GET /api/health` returns non-200
- API key is visible in browser source or console
