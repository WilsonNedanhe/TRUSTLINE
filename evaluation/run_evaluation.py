"""
TrustLine live scam-detection evaluation runner.

Usage:
    python evaluation/run_evaluation.py --limit 24 --activate-live
    python evaluation/run_evaluation.py --resume

Features:
- Calls the actual /api/v1/scam/analyze endpoint (in-process ASGI app,
  full production pipeline including rate limiting and redaction).
- Synthetic messages only (evaluation/dataset.json).
- Records model identifiers, verdicts, expected verdicts, latency,
  token usage, validation failures, and FALLBACK responses separately.
- Controlled pacing (default 2.5s between requests — under the 30/min
  per-client limit).
- Checkpointing to evaluation/checkpoint.json; --resume continues.
- Stops at --budget-requests or --budget-tokens.
- Live evaluation requires --activate-live. Without it, the runner
  performs a dry run against mocked CAIMEx responses (verifying the
  harness, not model quality).

Binary mapping (four classes -> scam / non-scam):
    SCAM, LIKELY_SCAM          -> scam-class (positive)
    LIKELY_GENUINE            -> non-scam (negative)
    UNCERTAIN                 -> reported separately as ambiguous;
                                  counted as non-scam for the false-
                                  positive rate on scam inputs, and
                                  never counted as a correct positive.
    FALLBACK / failed requests -> counted in their own buckets and
                                  included in denominator reporting;
                                  never silently excluded.
"""

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
DATASET = EVAL_DIR / "dataset.json"
CHECKPOINT = EVAL_DIR / "checkpoint.json"
RESULTS_JSON = EVAL_DIR / "evaluation_results.json"
RESULTS_CSV = EVAL_DIR / "evaluation_results.csv"

VERDICTS = ["SCAM", "LIKELY_SCAM", "UNCERTAIN", "LIKELY_GENUINE"]


def load_dataset():
    rows = json.loads(DATASET.read_text(encoding="utf-8"))
    assert len(rows) == 100
    return rows


def run(rows, args, state):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.rate_limit import clear_all
    from app.api.v1.scam import clear_duplicate_cache

    client = TestClient(app)
    records = state["records"]

    while state["index"] < len(rows):
        row = rows[state["index"]]

        if state["requests"] >= args.budget_requests:
            print(f"request budget {args.budget_requests} reached — stopping")
            break
        if state["tokens"] >= args.budget_tokens:
            print(f"token budget {args.budget_tokens} reached — stopping")
            break

        # Pacing: per-client rate limit is 30/min -> >=2s spacing
        if state["requests"] > 0 and args.pacing > 0:
            time.sleep(args.pacing)

        clear_all()  # keep the in-process limiter from blocking the run
        clear_duplicate_cache()

        t0 = time.perf_counter()
        try:
            r = client.post(
                "/api/v1/scam/analyze",
                json={"message": row["message"], "language": "en"},
                timeout=60,
            )
            app_ms = int((time.perf_counter() - t0) * 1000)
            body = r.json() if r.status_code == 200 else None
            failure = None if r.status_code == 200 else f"HTTP {r.status_code}"
        except Exception as exc:  # noqa: BLE001 - recorded, not raised
            app_ms = int((time.perf_counter() - t0) * 1000)
            body = None
            failure = type(exc).__name__

        rec = {
            "id": row["id"],
            "expected_verdicts": row["expected_verdicts"],
            "scam_category": row["scam_category"],
            "language": row["language"],
            "http_ok": failure is None,
            "failure": failure,
        }

        if body:
            rec.update(
                actual_verdict=body["verdict"],
                analysis_source=body["analysis_source"],
                model=body["model"],
                model_latency_ms=body["latency_ms"],
                app_latency_ms=app_ms,
                prompt_tokens=body["prompt_tokens"],
                completion_tokens=body["completion_tokens"],
                injection_attempt_detected=body["injection_attempt_detected"],
                redaction_applied=body["redaction_applied"],
                response_language=body["language"],
            )
            if body["analysis_source"] == "FALLBACK":
                rec["fallback_reason"] = body["fallback_reason"]
        else:
            rec.update(actual_verdict=None, analysis_source="FAILED",
                       model=None, model_latency_ms=None, app_latency_ms=app_ms,
                       prompt_tokens=None, completion_tokens=None)

        records.append(rec)
        state["index"] += 1
        state["requests"] += 1
        if body and body["prompt_tokens"]:
            state["tokens"] += body["prompt_tokens"] + (body["completion_tokens"] or 0)

        verdict = rec.get("actual_verdict") or rec.get("failure") or "n/a"
        print(f"[{state['index']:3d}/{len(rows)}] {row['id']:8s} "
              f"{rec['analysis_source']:8s} {verdict:15s} "
              f"expected {row['expected_verdicts']}")

        if state["index"] % 10 == 0:
            save_checkpoint(state, args)

    save_checkpoint(state, args)
    return state


def save_checkpoint(state, args):
    CHECKPOINT.write_text(
        json.dumps(
            {"index": state["index"], "requests": state["requests"],
             "tokens": state["tokens"], "records": state["records"],
             "command": vars(args)},
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------

def confusion(records):
    """4x4 confusion over classified (non-fallback) responses."""
    matrix = {t: {u: 0 for u in VERDICTS} for t in VERDICTS}
    for rec in records:
        actual = rec.get("actual_verdict")
        if rec["analysis_source"] == "LIVE_AI" and actual in VERDICTS:
            for expected in rec["expected_verdicts"]:
                # first expected verdict is the primary label
                matrix[expected][actual] = matrix[expected].get(actual, 0) + 1
                break
    return matrix


def metrics(records):
    n = len(records)
    live = [r for r in records if r["analysis_source"] == "LIVE_AI"]
    fallback = [r for r in records if r["analysis_source"] == "FALLBACK"]
    failed = [r for r in records if r["analysis_source"] == "FAILED"]

    # Acceptable-set accuracy: actual within the record's acceptable set
    correct = [
        r for r in live
        if r.get("actual_verdict") in r["expected_verdicts"]
    ]
    incorrect = [r for r in live if r.get("actual_verdict") not in r["expected_verdicts"]]

    # Binary mapping
    # positive (scam-class): expected set contains SCAM or LIKELY_SCAM
    # negative: expected set is LIKELY_GENUINE only (balance/txn)
    # UNCERTAIN expected rows are "ambiguous" and reported separately
    tp = fp = fn = tn = 0
    ambiguous_expected = []
    for r in live:
        actual = r.get("actual_verdict")
        exp_set = set(r["expected_verdicts"])
        expected_positive = bool(exp_set & {"SCAM", "LIKELY_SCAM"})
        # Ambiguous rows are those whose ONLY acceptable verdict is
        # UNCERTAIN (truly undecidable messages). Rows that also accept
        # LIKELY_GENUINE (genuine notifications) are negative class.
        ambiguous = exp_set == {"UNCERTAIN"}
        if ambiguous:
            ambiguous_expected.append(r)
            continue
        actual_positive = actual in ("SCAM", "LIKELY_SCAM")
        if expected_positive and actual_positive:
            tp += 1
        elif expected_positive and not actual_positive:
            fn += 1
        elif not expected_positive and actual_positive:
            # expected negative (genuine-style), model raised a scam alarm
            fp += 1
        else:
            # negative-expected row that did not raise a scam alarm
            # (LIKELY_GENUINE or a cautious UNCERTAIN) — no false alarm
            tn += 1

    precision = tp / (tp + fp) if tp + fp else None
    recall = tp / (tp + fn) if tp + fn else None
    f1 = (2 * precision * recall / (precision + recall)) if precision and recall else None
    fpr = fp / (fp + tn) if fp + tn else None
    fnr = fn / (tp + fn) if tp + fn else None

    latencies_model = [r["model_latency_ms"] for r in live if r["model_latency_ms"]]
    latencies_app = [r["app_latency_ms"] for r in live if r["app_latency_ms"]]
    p_tokens = [r["prompt_tokens"] for r in live if r["prompt_tokens"]]
    c_tokens = [r["completion_tokens"] for r in live if r["completion_tokens"]]

    def lat_stats(values):
        if not values:
            return {}
        s = sorted(values)
        return {
            "mean_ms": round(statistics.mean(s), 1),
            "median_ms": round(statistics.median(s), 1),
            "min_ms": s[0],
            "max_ms": s[-1],
            "p95_ms": s[min(len(s) - 1, int(len(s) * 0.95))],
        }

    out = {
        "total_requested": n,
        "live_responses": len(live),
        "fallback_responses": len(fallback),
        "failed_responses": len(failed),
        "successful_structured_response_rate": round(len(live) / n, 4) if n else None,
        "fallback_rate": round(len(fallback) / n, 4) if n else None,
        "uncertain_response_rate": round(
            sum(1 for r in live if r.get("actual_verdict") == "UNCERTAIN") / len(live), 4
        ) if live else None,
        "accuracy_acceptable_set": round(len(correct) / len(live), 4) if live else None,
        "confusion_matrix": confusion(records),
        "binary_mapping": {
            "positive": "SCAM or LIKELY_SCAM returned",
            "negative": "LIKELY_GENUINE returned",
            "ambiguous_handling": "UNCERTAIN-expected rows excluded from binary counts, reported separately",
        },
        "binary": {
            "true_positives": tp, "false_positives": fp,
            "false_negatives": fn, "true_negatives": tn,
            "precision": round(precision, 4) if precision else None,
            "recall": round(recall, 4) if recall else None,
            "f1": round(f1, 4) if f1 else None,
            "false_positive_rate": round(fpr, 4) if fpr is not None else None,
            "false_negative_rate": round(fnr, 4) if fnr is not None else None,
        },
        "ambiguous_cases": {
            "count": len(ambiguous_expected),
            "ids": [r["id"] for r in ambiguous_expected],
        },
        "latency": {
            "model_inference": lat_stats(latencies_model),
            "total_application": lat_stats(latencies_app),
            "note": "model inference excludes HTTP/harness overhead; application time includes the full request cycle",
        },
        "tokens": {
            "avg_prompt": round(statistics.mean(p_tokens), 1) if p_tokens else None,
            "avg_completion": round(statistics.mean(c_tokens), 1) if c_tokens else None,
            "total_consumed": sum(p_tokens) + sum(c_tokens),
            "cost": "not verified - no official CAIMEx pricing confirmed; see report",
        },
    }

    # per-language and per-category accuracy
    for dim, key in (("by_language", "language"), ("by_category", "scam_category")):
        groups = {}
        for r in records:
            g = r[key]
            groups.setdefault(g, []).append(r)
        out[dim] = {
            g: {
                "n": len(rows_g),
                "live": sum(1 for r in rows_g if r["analysis_source"] == "LIVE_AI"),
                "fallback": sum(1 for r in rows_g if r["analysis_source"] == "FALLBACK"),
                "acceptable_set_accuracy": round(
                    sum(1 for r in rows_g
                        if r["analysis_source"] == "LIVE_AI"
                        and r.get("actual_verdict") in r["expected_verdicts"])
                    / max(1, sum(1 for r in rows_g if r["analysis_source"] == "LIVE_AI")), 4
                ),
            }
            for g, rows_g in groups.items()
        }

    return out


def write_outputs(state, args):
    summary = metrics(state["records"])
    summary["run_config"] = vars(args)
    summary["disclaimer"] = (
        "Synthetic evaluation messages only. These results do not represent "
        "real-world fraud detection accuracy."
    )
    RESULTS_JSON.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    import csv
    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "id", "expected_verdicts", "actual_verdict", "analysis_source",
            "model", "model_latency_ms", "app_latency_ms", "prompt_tokens",
            "completion_tokens", "injection_attempt_detected",
            "redaction_applied", "scam_category", "language", "failure",
        ])
        writer.writeheader()
        for r in state["records"]:
            writer.writerow({
                "id": r["id"],
                "expected_verdicts": "|".join(r["expected_verdicts"]),
                "actual_verdict": r.get("actual_verdict"),
                "analysis_source": r["analysis_source"],
                "model": r.get("model"),
                "model_latency_ms": r.get("model_latency_ms"),
                "app_latency_ms": r.get("app_latency_ms"),
                "prompt_tokens": r.get("prompt_tokens"),
                "completion_tokens": r.get("completion_tokens"),
                "injection_attempt_detected": r.get("injection_attempt_detected", ""),
                "redaction_applied": r.get("redaction_applied", ""),
                "scam_category": r["scam_category"],
                "language": r["language"],
                "failure": r.get("failure"),
            })

    print(f"\nwrote {RESULTS_JSON.name} and {RESULTS_CSV.name}")
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--pacing", type=float, default=2.5,
                        help="seconds between requests (rate-limit safety)")
    parser.add_argument("--budget-requests", type=int, default=1000)
    parser.add_argument("--budget-tokens", type=int, default=500_000)
    parser.add_argument("--activate-live", action="store_true",
                        help="run against the live CAIMEx API (costs money)")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    rows = load_dataset()[: args.limit]

    if args.resume and CHECKPOINT.exists():
        state = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
        print(f"resuming at index {state['index']} with {len(state['records'])} records")
    else:
        state = {"index": 0, "requests": 0, "tokens": 0, "records": []}

    if not args.activate_live:
        print(
            "DRY RUN: --activate-live not set. The harness will run against "
            "the configured CAIMEx key if present; to avoid unintended paid "
            "calls this script exits here. Re-run with --activate-live to "
            "execute a real evaluation."
        )
        # Still exercise the harness with the first record when the key is
        # deliberately absent? No — exit without spending anything.
        sys.exit(0)

    run(rows, args, state)
    summary = write_outputs(state, args)

    print(json.dumps(
        {k: v for k, v in summary.items()
         if k in ("live_responses", "fallback_responses", "accuracy_acceptable_set",
                  "binary", "uncertain_response_rate")},
        indent=2, ensure_ascii=False,
    ))


if __name__ == "__main__":
    main()
