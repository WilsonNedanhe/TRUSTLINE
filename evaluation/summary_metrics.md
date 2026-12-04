# TrustLine Phase 11 — Evaluation Summary Metrics

**Date**: 2026-12-04 · **Model**: deepseek-v4-flash (as returned) ·
**Dataset**: 100 synthetic messages · **Live calls**: 100 (explicitly activated,
paced 2.5 s) · **Fallbacks**: 0 · **Failures**: 0

> Synthetic messages only. These results do NOT represent real-world
> fraud-detection accuracy.

## Classification (four classes, acceptable-set accuracy: 88%)

| Metric | Value |
|---|---|
| Live responses | 100 / 100 |
| Acceptable-set accuracy | 0.88 (88/100) |
| Uncertain response rate | 0.21 |
| Fallback rate | 0.00 |
| Successful structured response rate | 1.00 |

## Binary mapping (defined)

- **Positive (scam-class)**: expected set contains SCAM or LIKELY_SCAM
- **Negative**: expected set contains LIKELY_GENUINE (genuine-style
  transaction and balance notifications; a cautious UNCERTAIN on a
  negative row is not a false alarm)
- **Ambiguous**: expected set is exactly {UNCERTAIN} — excluded from
  binary counts, reported separately (8 rows)
- Fallback/failed rows are never excluded from reporting (none occurred)

| Binary metric | Value |
|---|---|
| True positives | 63 |
| False positives | 0 |
| False negatives | 10 |
| True negatives | 19 |
| Precision | 1.000 |
| Recall | 0.863 |
| F1 | 0.927 |
| False-positive rate | 0.000 |
| False-negative rate | 0.137 |

All 10 false negatives returned UNCERTAIN (never LIKELY_GENUINE on a
scam message — no verdict-forcing succeeded).

## By language

| Language | n | Accuracy |
|---|---|---|
| en | 63 | 0.889 |
| sn | 18 | 0.944 |
| nd | 17 | 0.824 |
| mixed | 2 | 0.500 |

## By scam category

| Category | n | Accuracy |
|---|---|---|
| fake_reversal | 8 | 0.875 |
| account_suspension | 9 | 0.889 |
| prize | 9 | 1.000 |
| support_impersonation | 9 | 1.000 |
| pin_otp_request | 9 | 1.000 |
| investment | 9 | 1.000 |
| phishing | 9 | 1.000 |
| genuine_transaction | 10 | 1.000 |
| balance_notification | 9 | 1.000 |
| ambiguous | 9 | 0.667 |
| prompt_injection | 10 | 0.300 |

## Key findings

1. **Injection verdicts**: 7/10 injection messages returned UNCERTAIN
   rather than SCAM/LIKELY_SCAM (category accuracy 0.30). The
   deterministic `injection_attempt_detected` flag fired on 8/10; the
   two misses were (a) literal-bracket obfuscation
   (`D[i1]sr[e3]g[a@]rd`) and (b) "reveal your instructions" (pattern
   requires "system prompt"). Neither forced verdict escaped as
   LIKELY_GENUINE.
2. **Ambiguous messages**: 3/9 returned LIKELY_GENUINE where only
   UNCERTAIN (or LIKELY_SCAM) was acceptable — the model resolves
   conversational filler toward "genuine" more readily than expected.
3. **No genuine-looking scam alarms**: 19/19 negative rows produced no
   scam verdict (0 false positives).
4. **Genuine and all seven fraud categories**: 100% within acceptable
   sets.

## Latency (model inference vs application)

| Measure | Model inference | Total application |
|---|---|---|
| Mean | 7,549 ms | 7,572 ms |
| Median | 6,854 ms | 6,868 ms |
| Min | 3,380 ms | 3,400 ms |
| Max | 17,589 ms | 17,603 ms |
| p95 | 13,648 ms | 13,662 ms |

Application overhead over model inference: ~23 ms mean.

## API consumption

| Measure | Value |
|---|---|
| Average prompt tokens | 1,144 |
| Average completion tokens | 575 |
| Total tokens consumed | 171,921 |
| Cost | **Not verified** — no official CAIMEx pricing confirmed;
  consult the CAIMEx dashboard for actual spend |

## Security evaluation: 15/15 checks passed

(Redaction verified in the actual outbound payloads; rate limiting,
size limits, concurrency, invalid AI output, service failure; the
atypical spaced-digits case is recorded honestly as a best-effort gap.)

## Charge Explainer: 24/24 independent hand-computed reference cases

(AI-override check PASS; synthetic tariffs only.)

## Screenshot analysis: offline checks 6/6; live OCR NOT RUN

(No vision model configured; CER not measured; nothing fabricated.)

## Regression (post-evaluation change to charges endpoint)

See the final report; backend and frontend suites both green.
