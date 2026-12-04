# TrustLine — Project Summary

**Team**: [Update with actual team names before submission]  
**Track**: Financial inclusion / Consumer protection  
**Event**: Econet E-Novate Hackathon 2026  
**Tag**: v1.0.0-rc.1 (commit `d7b4f37`)

---

## Problem statement

Zimbabwean mobile money users face two interconnected problems without
adequate digital tools:

**1. Fraud**: scammers send convincing SMS messages impersonating
EcoCash, Econet, OneMoney, and financial institutions. They create
urgency, request PINs and OTPs, announce fake prizes, and threaten
account suspension. Users have no fast, accessible way to check whether
a message is a scam before acting.

**2. Opaque charges**: mobile-money and telecommunications deductions
often arrive without clear explanation. Users cannot quickly verify
whether a charge matches the published tariff, and raising a support
enquiry requires knowing both the tariff and the right contact.

Both problems disproportionately affect users who may have limited
financial literacy, may read Shona or Ndebele rather than English, and
may not have easy access to official support channels.

---

## Solution

TrustLine is an AI-powered fraud detection and charge transparency tool
that makes two things accessible:

### Scam Checker

Paste any suspicious SMS or mobile-money message. TrustLine:
1. Redacts sensitive information (phone numbers, PINs, emails) before
   sending anything to the AI.
2. Sends the sanitized message to CAIMEx for analysis.
3. Returns a structured verdict: SCAM, LIKELY SCAM, UNCERTAIN, or
   LIKELY GENUINE — with an explanation, risk level, specific red flags,
   and recommended actions.
4. Never stores customer messages.
5. Responds in English, Shona, or Ndebele.

### Charge Explainer

Paste a deduction notification or enter the details manually. TrustLine:
1. Extracts billing information using CAIMEx (or uses your direct input).
2. Looks up the applicable tariff in its registry.
3. Calculates the expected charge using exact Decimal arithmetic.
4. Compares the expected charge to the actual deduction.
5. If a discrepancy is found, generates a polite support enquiry draft.

**Important**: the registry currently contains synthetic demonstration
tariffs only. Real operator rates have not yet been verified and added.

---

## What is actually working

| Feature | Status |
|---|---|
| Scam Checker (live AI) | ✅ |
| Charge Explainer (manual input) | ✅ |
| Charge Explainer (AI message extraction) | ✅ |
| English interface | ✅ |
| Shona interface (machine-translated) | ✅ |
| Ndebele interface (machine-translated) | ✅ |
| Screenshot analysis | ❌ Disabled |
| Verified operator tariffs | ❌ Synthetic only |
| Native-speaker translation review | ❌ Pending |

---

## Technical approach

| Layer | Technology |
|---|---|
| Frontend | React 19, TypeScript 5, Vite 8, Tailwind CSS v4 |
| Backend | Python 3.13, FastAPI 0.165, Uvicorn |
| AI inference | CAIMEx API (deepseek-v4-flash returned in live eval) |
| Financial arithmetic | Python `decimal.Decimal` — no floats |
| Container | Docker multi-stage, non-root user |
| Hosting | Render (or any Docker-compatible PaaS) |

---

## Measured performance

All figures from Phase 11 live evaluation (100 synthetic messages,
2026-12-04). These do not represent real-world accuracy.

| Metric | Value |
|---|---|
| Scam detection F1 | 0.9265 |
| Precision | 1.000 |
| Recall | 0.863 |
| False-positive rate | 0.000 |
| Acceptable-set accuracy | 0.88 |
| Mean inference latency | 7.5 s |
| p95 latency | 13.6 s |

---

## AI-assisted development disclosure

TrustLine was built with AI-assisted coding tools throughout. All test
results, evaluation metrics, and security findings reported are actual
measured values. Financial calculations use deterministic Python Decimal
arithmetic independent of any AI model.
