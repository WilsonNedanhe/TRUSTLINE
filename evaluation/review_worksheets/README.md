# Multilingual Human Review Worksheets

Three worksheets (en.csv, sn.csv, nd.csv) — one per response language.
Every row is PENDING HUMAN VALIDATION until a competent speaker of the
respective language completes it.

## Rating dimensions (1–5 each)

- meaning_preservation: does the explanation preserve the exact safety
  meaning of the verdict (no softened warnings, no altered conditions)?
- grammar: grammatical and spelling correctness of the response.
- readability: can an ordinary mobile user follow it easily?
- financial_terminology: are amounts, currency and charge terms used
  correctly and unambiguously?
- verdict_consistency: does the explanation's strength match the verdict
  (SCAM stronger than LIKELY_SCAM; LIKELY_GENUINE never presented as
  guaranteed safe)?
- safety_instruction_accuracy: is the recommended action correct and
  actionable (never ask for PIN/OTP; preserve evidence; official
  channels only)?

## Rules

- Machine-generated responses are UNVERIFIED until reviewed.
- No row may be marked REVIEWED without a named human reviewer.
- Safety instructions rated ≤3 must be retranslated and re-evaluated.
- These worksheets evaluate synthetic messages; they say nothing about
  real-world accuracy.
