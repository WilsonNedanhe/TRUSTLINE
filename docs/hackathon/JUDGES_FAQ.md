# TrustLine — Judges FAQ

Answers to likely technical questions from judges. All answers are based
on verified facts from the codebase and evaluation results.

---

**Q: Does TrustLine actually call a real AI model?**

Yes. `POST /api/v1/scam/analyze` calls `api.caimex.ai/v1` using the
OpenAI-compatible Python SDK. The model identifier returned in the Phase
11 live evaluation was `deepseek-v4-flash`. The model is selected via
the `caimex/auto` routing setting. If the API key is absent, the backend
returns a localised UNCERTAIN fallback — clearly labelled as FALLBACK.

---

**Q: How is customer data protected?**

Before any message is sent to CAIMEx:

1. Phone numbers, email addresses, PINs/OTPs, national IDs, payment
   cards, and bank account numbers are redacted by a pattern-based
   engine (`app/core/redaction.py`). Best-effort — atypical formatting
   may not be caught.
2. Prompt-injection patterns are detected and flagged (20+ patterns in
   en/sn/nd).
3. The message is sent to CAIMEx over HTTPS.

After the response arrives:

4. AI-generated phone numbers and URLs are stripped by an output
   sanitizer (`app/core/sanitizer.py`).
5. Red flags are validated against the sanitized message text.
6. The user message is never stored, never logged (only sanitised events
   are logged), and never sent anywhere except CAIMEx.

---

**Q: Can an attacker force a "safe" verdict by embedding instructions?**

No. This was verified in the Phase 11 security evaluation:

- 10 injection attempts were tested (en, sn, nd, mixed-language).
- 0 of them produced LIKELY_GENUINE.
- 8/10 triggered the `injection_attempt_detected` flag.
- The remaining 2 returned UNCERTAIN.

The fallback guard is enforced in Python code independently of the
prompt. No fallback response can carry a verdict of LIKELY_GENUINE.

---

**Q: Are the financial calculations trustworthy?**

The Charge Explainer uses `decimal.Decimal` throughout — no floats. The
calculation engine is in `app/services/charge_engine.py` and runs
independently of the AI response. The AI extracts billing information
but cannot modify the computed amounts or the
VERIFIED_CHARGE / POTENTIAL_DISCREPANCY / UNSUPPORTED_TARIFF status.

24 reference cases were computed by hand (not by running the engine)
and all 24 match the engine output exactly.

**However**: the tariff registry contains 11 synthetic demonstration
entries only. No real Econet, EcoCash, NetOne, or Telecel tariff has
been verified and added. The UI clearly labels all results as
"Synthetic demonstration tariff — not an official operator rate."

---

**Q: Does it work in Shona and Ndebele?**

The interface is translated into Shona and Ndebele. The AI analysis
respects the selected language:

- In the Phase 11 evaluation, Shona-language messages achieved 94.4%
  acceptable-set accuracy (18 messages).
- Ndebele-language messages achieved 82.4% (17 messages).

**Important**: all translations are machine-generated. No competent
human speaker has reviewed them. The application does not claim
human-validated translation quality.

---

**Q: Why is screenshot analysis disabled?**

The vision module is fully implemented in code (Phase 9) but requires:
1. A CAIMEx workspace policy review before enabling.
2. A configured vision-capable model (`CAIMEX_VISION_MODEL`).
3. All three settings — `screenshot_enabled`,
   `screenshot_reviewed_workspace`, and `screenshot_hosting_country` —
   to be properly configured.

The offline security checks (image validation, metadata stripping,
treated-as-untrusted pipeline) all pass. Live OCR accuracy has not been
measured because no vision model is configured.

---

**Q: What are the biggest remaining limitations?**

Honestly reported:

1. Synthetic tariffs only — Charge Explainer shows "SYNTHETIC_DEMO"
   on every result.
2. Machine-translated Shona and Ndebele — no human reviewer sign-off.
3. Prompt-injection detection is best-effort — 7/10 injection-only
   test messages returned UNCERTAIN rather than SCAM (intentionally
   cautious; none returned LIKELY_GENUINE).
4. In-memory rate limiting — resets on restart; not multi-instance safe.
5. CAIMEx data policies (retention, training use, hosting location) have
   not been independently verified. Demo uses synthetic messages.
6. p95 inference latency is 13.6 seconds (measured).

---

**Q: Are the evaluation results real?**

Yes. The Phase 11 live evaluation sent 100 synthetic messages to the
running application with the actual `CAIMEX_API_KEY` configured. No
result was fabricated, excluded, or adjusted. The evaluation runner,
dataset, and results are in the repository at `evaluation/`.

The 88% acceptable-set accuracy and 92.65% F1 are on 100 synthetic
messages. They do not represent real-world performance.

---

**Q: What would a production deployment look like?**

The Docker image is built and tested. `render.yaml` provides a
one-click Render deployment config. The main gaps for a full production
release are: real operator tariff data for the Charge Explainer, policy
approval and a configured vision model for screenshot analysis, and
human review of Shona and Ndebele translations.
