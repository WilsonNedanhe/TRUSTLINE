# TrustLine — DevPost Submission Draft

> **Instructions**: Fill in the placeholders marked [TEAM] and [URL]
> before submission. Do not alter the technical accuracy of any claim.

---

## Project name

TrustLine

## Tagline

AI-powered fraud detection and charge transparency for Zimbabwean mobile users.

## The problem

Zimbabwe's mobile money ecosystem serves millions of people, but two
problems undermine trust:

**Scams**: fraudulent SMS messages impersonate EcoCash, Econet, and
banks. They request PINs and OTPs, announce fake prizes, and threaten
account suspension. For users who rely on mobile money for daily
transactions, a single mistake can mean losing their entire balance.

**Mysterious charges**: deductions arrive without clear explanation.
Verifying whether a charge matches the published tariff requires knowing
the tariff, finding the right contact, and navigating a support system
— all while uncertain whether the problem is real.

Both problems are worse for users who read Shona or Ndebele rather than
English.

## The solution

TrustLine puts two tools in the browser:

**Scam Checker**: paste any suspicious SMS. TrustLine redacts sensitive
information, sends the sanitized message to CAIMEx for AI analysis, and
returns a clear verdict — SCAM, LIKELY SCAM, UNCERTAIN, or LIKELY
GENUINE — with an explanation, risk level, and actionable guidance.
Responses are available in English, Shona, and Ndebele.

**Charge Explainer**: paste a deduction notification or enter the
details manually. TrustLine calculates the expected charge using exact
Decimal arithmetic against a tariff registry and shows any difference.
If a discrepancy is found, it generates a polite support enquiry draft.

## How it's built

- **Frontend**: React 19 / TypeScript / Vite / Tailwind CSS v4
- **Backend**: Python 3.13 / FastAPI 0.165 / Uvicorn
- **AI inference**: CAIMEx API (model: deepseek-v4-flash via caimex/auto routing)
- **Financial arithmetic**: Python `decimal.Decimal` — no floats
- **Deployment**: Docker multi-stage build, deployable to Render

## CAIMEx integration

TrustLine uses CAIMEx through the OpenAI-compatible Python SDK with
versioned system prompts (scam detection v2.0.0, charge extraction
v1.1.0). The charge extraction prompt uses tool calling — a
`lookup_expected_charge` tool backed by the deterministic engine.

The backend applies redaction, injection detection, output sanitization,
and red-flag grounding independently in Python. Financial results come
from the Python engine; the AI explains, never overrides.

## Measured results

(Phase 11 live evaluation, 100 synthetic messages, 2026-12-04)

- Scam detection F1: **0.927**
- Precision: **1.000** (zero false positives — no genuine message
  incorrectly flagged as a scam)
- Recall: 0.863
- 15/15 security checks pass (redaction verified in outbound payloads)
- 24/24 hand-computed charge reference cases match the engine

**These results are on synthetic data and do not represent real-world accuracy.**

## What we learned

Building responsibly is slower than building quickly. We spent as much
time on redaction, injection detection, output sanitization, fallback
safety, and honest labelling of limitations as on the core features.
Every claim in the UI and documentation is backed by measured evidence.

## Limitations (disclosed)

- Charge tariff registry: synthetic demonstration values only
- Translations: machine-generated, no human review completed
- Screenshot analysis: disabled pending policy review
- AI inference latency: 7.5 s mean, 13.6 s p95

## Demo URL

[URL — set before submission]

## Repository

[URL — set before submission]

## Team

[TEAM — names and roles]

## AI-assisted development disclosure

This project was developed with AI-assisted coding tools. All test
results and evaluation metrics are measured values, not AI-generated
summaries.
