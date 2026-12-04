"""Opt-in synthetic CAIMEx validation. Recording is an explicit, separate switch."""
import json
import os
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from app.main import app

DATASET = Path(__file__).resolve().parents[1] / "docs" / "translation_review.json"


@pytest.mark.skipif(os.getenv("TRUSTLINE_LIVE_MULTILINGUAL") != "1", reason="Opt-in synthetic CAIMEx calls")
def test_live_multilingual(tmp_path):
    rows = json.loads(DATASET.read_text(encoding="utf-8"))
    record = os.getenv("TRUSTLINE_RECORD_MULTILINGUAL") == "1"
    if record:
        assert all(row["review_status"] == "UNVERIFIED" and not row["reviewer_comments"] for row in rows)
        assert not any(row[field] is not None for row in rows for field in (
            "translation_accuracy_rating", "meaning_preservation_rating", "safety_guidance_rating"))
    failures = []
    with TestClient(app) as client:
        for row in rows:
            response = client.post("/api/v1/scam/analyze", json={
                "message": row["original_message"], "language": row["selected_response_language"],
            })
            response.raise_for_status()
            result = response.json()
            live = result["analysis_source"] == "LIVE_AI"
            row.update(actual_verdict=result["verdict"], analysis_source=result["analysis_source"],
                       ai_generated_explanation=result["explanation"] if live else None,
                       model=result["model"], latency_ms=result["latency_ms"],
                       prompt_tokens=result["prompt_tokens"], completion_tokens=result["completion_tokens"])
            print(row["id"], result["analysis_source"], result["verdict"], result["latency_ms"])
            if not live or result["language"] != row["selected_response_language"]:
                failures.append(row["id"])
    output = DATASET if record else tmp_path / "translation_review.json"
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    assert not failures, failures

