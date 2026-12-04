# TrustLine ZW — Native-Speaker Translation Review Checklist

## Status of all machine translations

**Every Shona and Ndebele string in TrustLine is machine-generated and
UNVERIFIED.** This includes:

- `frontend/src/locales/sn.json` and `frontend/src/locales/nd.json`
  (interface copy)
- `app/core/language.py` (fallback safety guidance)
- `app/data/charge_languages.json` (Charge Explainer guidance and
  complaint drafts)
- The AI-generated explanations recorded in
  `docs/translation_review.json`

No human validation has been performed. Nothing in the product claims
native-speaker approval.

## Reviewer requirements

Each language should be reviewed by at least two competent speakers who:

- Read and write the language fluently (Shona reviewers for Shona,
  Ndebele reviewers for Ndebele; a bilingual English reference is
  available).
- Are familiar with everyday mobile-money terminology in Zimbabwe
  (EcoCash, airtime, PIN/OTP usage).
- Are briefed that safety accuracy matters more than stylistic polish.

## Per-string review procedure

For each translated string, the reviewer rates on a 1–5 scale:

| Dimension | Question |
|---|---|
| Translation accuracy | Does the translation say what the English source says, with correct grammar and spelling? |
| Meaning preservation | Is the safety or financial meaning preserved exactly — no softened warnings, no altered amounts or conditions? |
| Safety guidance quality | Would an ordinary reader understand what to do (or not do) after reading it? |

Record: `5` = publishable as-is, `4` = minor fix, `3` = needs rework,
`≤2` = reject and re-translate.

## Safety-critical strings (review first)

These strings carry life-safety or financial consequences and must be
rated `5` before any production claim of localization:

1. Fallback explanation, actions, and disclaimer (all three languages)
   — `app/core/language.py`
2. The verdict labels and their glosses (SCAM, LIKELY SCAM, UNCERTAIN,
   LIKELY GENUINE) — locale files
3. "Never share your PIN/OTP" guidance — all occurrences
4. Charge Explainer status explanations (VERIFIED_CHARGE /
   POTENTIAL_DISCREPANCY / UNSUPPORTED_TARIFF) —
   `app/data/charge_languages.json`
5. The complaint draft templates — must remain polite and
   non-accusatory in every language
6. The privacy notice and the AI safety disclaimer

## Dataset review (docs/translation_review.json)

Each row already carries the recording fields. A reviewer completes:

- `translation_accuracy_rating` (1–5)
- `meaning_preservation_rating` (1–5)
- `safety_guidance_rating` (1–5)
- `reviewer_comments` (free text; note any meaning drift)
- `review_status`: UNVERIFIED → REVIEWED or REVISE

Rules:
- Do not overwrite `ai_generated_explanation` or the model metadata;
  they are the record under review.
- If the verdict itself seems wrong, flag it in the comments — verdicts
  are not translation issues but they matter for the review decision.
- A row may only be marked REVIEWED when all three ratings are ≥ 4.
- Machine-generated translations must never be marked REVIEWED without
  a named human reviewer.

## Sign-off

Production localization claims require, per language:

- [ ] All safety-critical strings rated ≥ 4 by two independent reviewers
- [ ] All dataset rows rated ≥ 4 or revised and re-tested
- [ ] Reviewer names and dates recorded in this file
- [ ] The UI "unverified translations" posture removed only after sign-off

| Language | Reviewer 1 | Reviewer 2 | Date | Outcome |
|---|---|---|---|---|
| Shona | _pending_ | _pending_ | — | UNVERIFIED |
| Ndebele | _pending_ | _pending_ | — | UNVERIFIED |

## Out-of-band checks (recommended)

- Show translated fallback actions to 3+ ordinary users; ask them to
  restate the instruction in their own words.
- Ask reviewers specifically: "Could this phrasing be mistaken for
  permission to share a PIN or OTP?" Any yes fails the string.
