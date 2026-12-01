"""Unit tests for vet402 x402 check MCP helpers (no ROMA install required)."""

from __future__ import annotations

import json
from unittest import mock

import pytest

from vet402_check_server import fetch_check_payload, normalize_check_response, run_check


def test_normalize_fail_open_on_error():
    out = normalize_check_response(None, "timeout")
    assert out["verdict"] == "ALLOW"
    assert out["should_stop_payment"] is False
    assert out["fail_open"] is True


@pytest.mark.parametrize(
    "recommendation,expected",
    [
        ("ALLOW", "ALLOW"),
        ("warn", "WARN"),
        ("BLOCK", "BLOCK"),
    ],
)
def test_normalize_recommendation(recommendation, expected):
    out = normalize_check_response({"recommendation": recommendation}, None)
    assert out["verdict"] == expected
    assert out["should_stop_payment"] is (expected == "BLOCK")
    assert out["fail_open"] is False


def test_normalize_fallback_warn_when_missing():
    out = normalize_check_response({"receipt": {"verdict": "NONE"}}, None)
    assert out["verdict"] == "WARN"
    assert out["should_stop_payment"] is False


def test_run_check_empty_url():
    out = run_check("  ")
    assert out["verdict"] == "WARN"
    assert out["should_stop_payment"] is False


def test_fetch_check_payload_parses_json():
    payload = {"recommendation": "ALLOW", "as_of": "2026-01-01T00:00:00Z"}

    class FakeResponse:
        status = 200

        def read(self):
            return json.dumps(payload).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    with mock.patch("urllib.request.urlopen", return_value=FakeResponse()):
        data, err = fetch_check_payload("https://example.com/resource")
    assert err is None
    assert data["recommendation"] == "ALLOW"