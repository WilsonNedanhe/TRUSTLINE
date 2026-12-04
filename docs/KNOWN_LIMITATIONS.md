# TrustLine — Known Limitations

## AI and accuracy

- **Synthetic evaluation only**: Phase 11 evaluation used 100 synthetic
  messages. The 88% acceptable-set accuracy and 92.65% F1 on that set
  do NOT represent real-world performance.
- **Prompt injection not absolute**: 7/10 injection-only messages
  produced UNCERTAIN rather than SCAM (deliberately cautious), and two
  pattern gaps exist: heavily obfuscated text and "reveal your
  instructions" phrasing.
- **Ambiguous messages**: the model resolves short conversational
  messages toward LIKELY_GENUINE more readily than expected.

## Tariffs and calculations

- **Synthetic tariffs only**: the Charge Explainer tariff registry
  contains demonstration values only. No real Econet, EcoCash, NetOne
  or Telecel tariff has been independently verified.
- VERIFIED_CHARGE means the deduction matched the synthetic tariff
  entry — it does not confirm the operator's billing was correct.

## Redaction

- **Best-effort**: pattern-based redaction cannot catch all formatting
  variants. Atypical digit spacing (0 7 7 1 …), uncommon separators,
  or non-ASCII digits may not be redacted.

## Languages

- **Machine-generated translations**: all Shona and Ndebele copy is
  machine-generated and unreviewed by a competent human speaker.
  Ratings in `docs/translation_review.json` are null; worksheets in
  `evaluation/review_worksheets/` are PENDING_HUMAN_VALIDATION.

## Infrastructure

- **In-memory rate limiting**: not shared across workers or restarts.
  For multi-instance deployments, add Redis.
- **CAIMEx data handling**: model inference hosting location, data
  retention period, and training-use policies have not been
  independently verified. The hackathon demo should use synthetic
  messages only until this is confirmed.

## Screenshot analysis

- **Disabled**: `SCREENSHOT_ENABLED=false`. The module requires a
  workspace policy review and an approved vision model before it can be
  enabled in production.

## Security

- No user authentication (anyone with the URL can submit, rate-limited).
- CSP is permissive for `unsafe-inline` styles — tighten before general
  public release.

## Performance

- CAIMEx inference: mean 7.5 s, p95 13.6 s. Users on slow networks may
  experience perceived timeouts before the 45 s client timeout fires.
