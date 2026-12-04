"""Recompute metrics from the saved checkpoint without new API calls."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from evaluation.run_evaluation import write_outputs, metrics  # noqa: E402

state = json.loads((Path(__file__).resolve().parent / "checkpoint.json").read_text(encoding="utf-8"))
# Reuse the stored run config
class Args:
    limit = 100
    pacing = 2.5
    budget_requests = 100
    budget_tokens = 500000
    activate_live = True
    resume = True

args = Args()
summary = write_outputs(state, args)
print(json.dumps({
    "live": summary["live_responses"],
    "fallback": summary["fallback_responses"],
    "accuracy": summary["accuracy_acceptable_set"],
    "binary": summary["binary"],
    "ambiguous": summary["ambiguous_cases"]["count"],
    "uncertain_rate": summary["uncertain_response_rate"],
    "latency": summary["latency"],
    "tokens": summary["tokens"],
}, indent=2, ensure_ascii=False))
