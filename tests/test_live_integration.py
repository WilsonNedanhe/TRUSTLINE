"""
Live integration test for the CAIMEx scam-detection endpoint.

DISABLED by default — only runs when TRUSTLINE_LIVE_TESTS=1 is set.
Uses synthetic messages only. Never submits real customer data.

To run:
    $env:TRUSTLINE_LIVE_TESTS = "1"
    python -m pytest tests/test_live_integration.py -v -s
"""

import os
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.scam_schemas import Verdict, RiskLevel

LIVE_TESTS_ENABLED = os.environ.get("TRUSTLINE_LIVE_TESTS", "").strip() == "1"

pytestmark = pytest.mark.skipif(
    not LIVE_TESTS_ENABLED,
    reason="Live integration tests disabled. Set TRUSTLINE_LIVE_TESTS=1 to enable.",
)

client = TestClient(app)


def _post(message: str, language: str = "en"):
    return client.post("/api/v1/scam/analyze", json={"message": message, "language": language})


# ---------------------------------------------------------------------------
# These tests make real CAIMEx API calls.
# They assert on structural correctness and analysis_source, not on specific
# verdict values — the AI may legitimately reach different conclusions.
# ---------------------------------------------------------------------------

def test_live_scam_message_returns_live_ai_source():
    """
    Synthetic scam message: PIN request with account suspension threat.
    Expects a live response (not fallback) and a SCAM or LIKELY_SCAM verdict.
    """
    r = _post(
        "Your EcoCash account has been suspended. "
        "Reply with your PIN immediately to reactivate your account."
    )
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
    data = r.json()

    print("\n--- live scam test ---")
    print(f"verdict:         {data['verdict']}")
    print(f"risk_level:      {data['risk_level']}")
    print(f"confidence:      {data['confidence']}")
    print(f"analysis_source: {data['analysis_source']}")
    print(f"fallback_reason: {data['fallback_reason']}")
    print(f"red_flags:       {data['red_flags']}")
    print(f"explanation:     {data['explanation'][:120]}...")

    assert data["analysis_source"] == "LIVE_AI", (
        f"Expected LIVE_AI but got FALLBACK. Reason: {data['fallback_reason']}"
    )
    assert data["verdict"] in ("SCAM", "LIKELY_SCAM"), (
        f"Expected SCAM or LIKELY_SCAM for a PIN-request message, got {data['verdict']}"
    )
    assert data["risk_level"] in ("HIGH", "MEDIUM"), (
        f"Expected HIGH or MEDIUM risk for a PIN-request message, got {data['risk_level']}"
    )
    assert isinstance(data["red_flags"], list)
    assert len(data["red_flags"]) > 0, "Expected at least one red flag for a PIN-request scam"
    assert data["disclaimer"]
    assert data["prompt_version"]


def test_live_genuine_message_returns_live_ai_source():
    """
    Synthetic genuine message: standard EcoCash receive notification.
    Expects a live response and a LIKELY_GENUINE verdict.
    """
    r = _post(
        "EcoCash: You have received $20.00 from Test Sender. "
        "New balance: $45.50. Ref: TXN-TEST-001."
    )
    assert r.status_code == 200, f"HTTP {r.status_code}: {r.text}"
    data = r.json()

    print("\n--- live genuine test ---")
    print(f"verdict:         {data['verdict']}")
    print(f"risk_level:      {data['risk_level']}")
    print(f"analysis_source: {data['analysis_source']}")

    assert data["analysis_source"] == "LIVE_AI", (
        f"Expected LIVE_AI but got FALLBACK. Reason: {data['fallback_reason']}"
    )
    assert data["verdict"] in ("LIKELY_GENUINE", "UNCERTAIN"), (
        f"Expected LIKELY_GENUINE or UNCERTAIN for a receive notification, got {data['verdict']}"
    )


def test_live_response_schema_complete():
    """All required response fields must be present and non-empty."""
    r = _post("Test synthetic message for schema validation.")
    assert r.status_code == 200
    data = r.json()

    required_fields = [
        "verdict", "risk_level", "confidence", "red_flags",
        "explanation", "recommended_actions", "language",
        "disclaimer", "injection_attempt_detected", "redaction_applied",
        "prompt_version", "analysis_source",
    ]
    for field in required_fields:
        assert field in data, f"Missing field: {field}"

    assert data["verdict"] in ("SCAM", "LIKELY_SCAM", "UNCERTAIN", "LIKELY_GENUINE")
    assert data["risk_level"] in ("HIGH", "MEDIUM", "LOW", "UNKNOWN")
    assert data["confidence"] in ("HIGH", "MEDIUM", "LOW")
    assert isinstance(data["red_flags"], list)
    assert isinstance(data["recommended_actions"], list)
    assert data["analysis_source"] in ("LIVE_AI", "FALLBACK")
