"""
Phase 7 — AI response safety tests.

Covers:
- Sanitization of AI-generated phone numbers and URLs
- Red-flag grounding in the sanitized message
- Fallback responses are never classified as genuine
- User-safe fallback reasons (no internal exception details)
- Controlled retry backoff
- Metrics token aggregation
- Verified-contact allowlist behaviour
"""

import asyncio
import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from openai import APITimeoutError

from app.main import app
from app.core.sanitizer import (
    sanitize_text,
    sanitize_response_fields,
    VERIFIED_URL_DOMAINS,
)
from app.core.grounding import ground_red_flags
from app.core.metrics import metrics
from app.services.scam_analyzer import _safe_fallback_reason

client = TestClient(app)


def _post(message: str, language: str = "en"):
    return client.post(
        "/api/v1/scam/analyze",
        json={"message": message, "language": language},
    )


def _mock_settings(**overrides):
    defaults = dict(
        caimex_api_key="test-key",
        caimex_base_url="https://api.test/v1",
        caimex_model="test-model",
        caimex_timeout=1.0,
        caimex_max_retries=0,
        rate_limit_rpm=10,
        rate_limit_global_rpm=100,
        rate_limit_concurrent=5,
        max_request_body_bytes=16384,
        cors_origins="http://localhost:5173",
    )
    defaults.update(overrides)
    return MagicMock(**defaults)


def _ai_json(**overrides):
    payload = dict(
        verdict="SCAM",
        risk_level="HIGH",
        confidence="HIGH",
        red_flags=["Direct PIN request", "Urgency pressure"],
        explanation="This message requests your PIN under time pressure.",
        recommended_actions=[
            "Do not share your PIN with anyone.",
            "Preserve the message as evidence (take a screenshot).",
            "Report the message to EcoCash by dialling *151# on your Econet line.",
        ],
        language="en",
    )
    payload.update(overrides)
    return json.dumps(payload)


def _setup_openai_mock(mock_cls, raw: str):
    instance = MagicMock()
    msg = MagicMock()
    msg.content = raw
    choice = MagicMock()
    choice.message = msg
    completion = MagicMock()
    completion.choices = [choice]
    completion.model = "test-model"
    usage = MagicMock()
    usage.prompt_tokens = 100
    usage.completion_tokens = 40
    completion.usage = usage
    instance.chat.completions.create = AsyncMock(return_value=completion)
    instance.__aenter__ = AsyncMock(return_value=instance)
    instance.__aexit__ = AsyncMock(return_value=False)
    mock_cls.return_value = instance
    return instance


# ---------------------------------------------------------------------------
# Sanitizer: unverified phone numbers and URLs never reach the user
# ---------------------------------------------------------------------------

class TestSanitizer:
    def test_strips_phone_numbers_from_ai_text(self):
        result = sanitize_text("Call the agent on 0771234567 now.")
        assert "0771234567" not in result
        assert "[removed]" in result

    def test_strips_international_phone_numbers(self):
        result = sanitize_text("Contact +263 77 123 4567 immediately.")
        assert "1234567" not in result.replace(" ", "")
        assert "[removed]" in result

    def test_preserves_verified_contact_codes(self):
        result = sanitize_text("Report by dialling *151# on your Econet line.")
        assert "*151#" in result
        assert "[removed]" not in result

    def test_strips_http_urls(self):
        result = sanitize_text("Verify at http://ecocash-verify.example.com now.")
        assert "ecocash-verify" not in result
        assert "[removed]" in result

    def test_strips_https_urls(self):
        result = sanitize_text("Click https://secure-update.co/auth to confirm.")
        assert "secure-update" not in result
        assert "[removed]" in result

    def test_strips_bare_domains(self):
        result = sanitize_text("Visit econet.co.zw for details.")
        assert "econet.co.zw" not in result

    def test_strips_card_numbers(self):
        result = sanitize_text("Card 4111111111111111 was used.")
        assert "4111111111111111" not in result

    def test_strips_national_id_format(self):
        result = sanitize_text("ID 63-890123-X-24 on file.")
        assert "63-890123" not in result

    def test_sanitizes_all_response_fields(self):
        flags, explanation, actions = sanitize_response_fields(
            red_flags=["Call 0771234567"],
            explanation="Dial 0771234567 or visit http://x.example.com.",
            recommended_actions=["Phone the agent at +263771234567."],
        )
        assert "0771234567" not in flags[0]
        assert "0771234567" not in explanation
        assert "x.example.com" not in explanation
        assert "771234567" not in actions[0]

    def test_clean_text_passes_through_unchanged(self):
        original = "Do not share your PIN. Preserve the message as evidence."
        assert sanitize_text(original) == original

    def test_verified_url_domains_allowlist_is_empty_by_default(self):
        # No third-party URL has been verified — nothing may be allowed through
        assert VERIFIED_URL_DOMAINS == []

    def test_amounts_are_not_stripped_from_explanations(self):
        result = sanitize_text("The message asks you to send $100 to an agent.")
        assert "$100" in result

    def test_verified_ussd_code_survives_in_recommendations(self):
        flags, explanation, actions = sanitize_response_fields(
            red_flags=[],
            explanation="A scam was detected.",
            recommended_actions=["Report to EcoCash by dialling *151#."],
        )
        assert "*151#" in actions[0]


# ---------------------------------------------------------------------------
# Grounding: red flags must trace back to the sanitized message
# ---------------------------------------------------------------------------

class TestGrounding:
    def test_grounded_flag_is_kept(self):
        flags = ground_red_flags(
            ["Direct PIN request"],
            sanitized_message="Please send your PIN to the agent now.",
            verdict="SCAM",
        )
        assert "Direct PIN request" in flags

    def test_ungrounded_flag_is_dropped(self):
        flags = ground_red_flags(
            ["Lottery winner claim", "Direct PIN request"],
            sanitized_message="Send your PIN now.",
            verdict="SCAM",
        )
        assert "Lottery winner claim" not in flags
        assert "Direct PIN request" in flags

    def test_urgency_matches_urgent(self):
        flags = ground_red_flags(
            ["Urgency pressure"],
            sanitized_message="Your account expires urgent action required.",
            verdict="SCAM",
        )
        assert flags == ["Urgency pressure"]

    def test_suspension_matches_suspended(self):
        flags = ground_red_flags(
            ["Account suspension threat"],
            sanitized_message="Your account will be suspended today.",
            verdict="SCAM",
        )
        assert flags == ["Account suspension threat"]

    def test_all_ungrounded_flags_for_scam_get_generic_summary(self):
        flags = ground_red_flags(
            ["Unrelated claim", "Another unrelated flag"],
            sanitized_message="Confirm your account details.",
            verdict="SCAM",
        )
        # Never an empty indicator list for a SCAM verdict
        assert len(flags) == 1

    def test_uncertain_allows_empty_flags(self):
        flags = ground_red_flags(
            ["Unrelated claim"],
            sanitized_message="Hello there.",
            verdict="UNCERTAIN",
        )
        assert flags == []

    def test_empty_input_returns_empty(self):
        assert ground_red_flags([], "any message", "SCAM") == []


# ---------------------------------------------------------------------------
# Fallback safety: never genuine, no internal details
# ---------------------------------------------------------------------------

class TestFallbackSafety:
    def test_fallback_reasons_are_user_safe(self):
        internal = [
            "api error: APIConnectionError http n/a",
            "Service unavailable after 3 attempt(s): APITimeoutError",
            "AI response was not valid JSON",
            "API key not configured",
        ]
        for reason in internal:
            safe = _safe_fallback_reason(reason)
            assert "Error" not in safe or "service" in safe.lower()
            # No Python exception class names leak
            for cls_name in ("APIConnectionError", "APITimeoutError", "OpenAIError"):
                assert cls_name not in safe
            # No HTTP statuses leak
            assert "http" not in safe.lower()

    def test_fallback_response_never_classified_genuine(self):
        """Force every failure path; fallback verdict must be UNCERTAIN."""
        cases = [
            (None, "Send your PIN now."),  # no API key
            ("not json", "Confirm your account details."),  # malformed JSON
        ]
        for raw, message in cases:
            with patch(
                "app.services.scam_analyzer.get_settings",
                return_value=_mock_settings(
                    caimex_api_key="" if raw is None else "test-key",
                ),
            ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
                if raw is not None:
                    _setup_openai_mock(mock_cls, raw)
                r = _post(message)
            assert r.status_code == 200
            data = r.json()
            assert data["analysis_source"] == "FALLBACK"
            assert data["verdict"] == "UNCERTAIN"
            assert data["risk_level"] == "UNKNOWN"

    def test_retry_backoff_is_applied(self):
        """Transient errors retry with a delay rather than immediately."""
        sleep_calls: list[float] = []

        async def fake_sleep(seconds: float):
            # Record only — never actually sleep in tests.
            # Note: this replaces the module attribute referenced by the
            # analyzer, so it must not call asyncio.sleep itself.
            sleep_calls.append(seconds)
            return None

        original_sleep = asyncio.sleep

        with patch(
            "app.services.scam_analyzer.get_settings",
            return_value=_mock_settings(caimex_max_retries=2),
        ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
            instance = MagicMock()
            instance.chat.completions.create = AsyncMock(
                side_effect=APITimeoutError(request=MagicMock())
            )
            instance.__aenter__ = AsyncMock(return_value=instance)
            instance.__aexit__ = AsyncMock(return_value=False)
            mock_cls.return_value = instance
            with patch("asyncio.sleep", new=fake_sleep):
                r = _post("Test message.")

        assert r.status_code == 200
        assert r.json()["analysis_source"] == "FALLBACK"
        # Backoff delays were attempted (0.5s then 1.0s per the schedule)
        assert len(sleep_calls) >= 2
        assert sleep_calls[0] == pytest.approx(0.5)
        assert sleep_calls[1] == pytest.approx(1.0)

    def test_backoff_is_capped(self):
        """Backoff never exceeds the 4-second cap regardless of attempt count."""
        from app.services.scam_analyzer import _BACKOFF_MAX_SECONDS

        schedule = [
            min(0.5 * (2 ** (a - 1)), _BACKOFF_MAX_SECONDS) for a in range(1, 8)
        ]
        assert all(s <= _BACKOFF_MAX_SECONDS for s in schedule)
        assert schedule[-1] == _BACKOFF_MAX_SECONDS


# ---------------------------------------------------------------------------
# Metrics: token aggregation without message content
# ---------------------------------------------------------------------------

class TestMetrics:
    def test_total_tokens_aggregated(self):
        before = metrics.snapshot()
        metrics.record_live_analysis(latency_ms=100, prompt_tokens=60, completion_tokens=30)
        after = metrics.snapshot()
        assert after["total_tokens"] == before["total_tokens"] + 90

    def test_snapshot_has_no_message_content_key(self):
        snap = metrics.snapshot()
        for key in snap:
            assert "message" not in key.lower()
            assert "content" not in key.lower()

    def test_null_tokens_are_ignored(self):
        before = metrics.snapshot()
        metrics.record_live_analysis(latency_ms=10, prompt_tokens=None, completion_tokens=None)
        after = metrics.snapshot()
        assert after["total_tokens"] == before["total_tokens"]


# ---------------------------------------------------------------------------
# End-to-end: sanitized output from a malicious AI response
# ---------------------------------------------------------------------------

class TestEndToEndSanitization:
    def test_ai_invented_phone_number_is_stripped_from_response(self):
        raw = _ai_json(
            recommended_actions=[
                "Call the fraud desk on 0771234567.",
                "Preserve the message as evidence.",
            ],
        )
        with patch(
            "app.services.scam_analyzer.get_settings",
            return_value=_mock_settings(),
        ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
            _setup_openai_mock(mock_cls, raw)
            r = _post("Send your PIN now urgently.")
        assert r.status_code == 200
        data = r.json()
        joined = json.dumps(data)
        assert "0771234567" not in joined

    def test_ai_invented_url_is_stripped_from_response(self):
        raw = _ai_json(
            explanation="Verify at http://ecocash-check.example.com immediately.",
        )
        with patch(
            "app.services.scam_analyzer.get_settings",
            return_value=_mock_settings(),
        ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
            _setup_openai_mock(mock_cls, raw)
            r = _post("Send your PIN now urgently.")
        assert r.status_code == 200
        assert "ecocash-check.example.com" not in r.json()["explanation"]

    def test_verified_contact_survives_end_to_end(self):
        raw = _ai_json()
        with patch(
            "app.services.scam_analyzer.get_settings",
            return_value=_mock_settings(),
        ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
            _setup_openai_mock(mock_cls, raw)
            r = _post("Send your PIN now urgently.")
        assert r.status_code == 200
        joined = json.dumps(r.json())
        assert "*151#" in joined

    def test_ungrounded_red_flag_removed_end_to_end(self):
        raw = _ai_json(
            red_flags=["Lottery winner claim", "Direct PIN request"],
        )
        with patch(
            "app.services.scam_analyzer.get_settings",
            return_value=_mock_settings(),
        ), patch("app.services.scam_analyzer.AsyncOpenAI") as mock_cls:
            _setup_openai_mock(mock_cls, raw)
            r = _post("Send your PIN now.")
        assert r.status_code == 200
        flags = r.json()["red_flags"]
        assert "Lottery winner claim" not in flags
        assert "Direct PIN request" in flags
