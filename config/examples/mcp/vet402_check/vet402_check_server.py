"""Stdio MCP server: check(x402 URL) -> ALLOW / WARN / BLOCK via vet402 public API.

Payment policy for agents consuming this tool:
- Only BLOCK should stop signing or paying.
- If the check HTTP call fails, time out, or returns an unexpected shape, the
  tool answers ALLOW with fail_open=true so agents do not halt on infrastructure noise.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from fastmcp import FastMCP

CHECK_BASE = "https://vet402.com/api/v1/check"
VERDICTS = frozenset({"ALLOW", "WARN", "BLOCK"})
HTTP_TIMEOUT_S = 15.0

mcp = FastMCP("x402-delivery-check")


def _upper_verdict(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip().upper()
    return candidate if candidate in VERDICTS else None


def fetch_check_payload(url: str) -> tuple[dict[str, Any] | None, str | None]:
    """GET vet402 check JSON. Returns (payload, error_tag)."""
    query = urllib.parse.urlencode({"url": url})
    request = urllib.request.Request(
        f"{CHECK_BASE}?{query}",
        headers={"Accept": "application/json", "User-Agent": "roma-mcp-x402-check/0.1"},
    )
    try:
        with urllib.request.urlopen(request, timeout=HTTP_TIMEOUT_S) as response:
            if response.status != 200:
                return None, f"http_{response.status}"
            body = response.read().decode("utf-8", errors="replace")
            return json.loads(body), None
    except urllib.error.HTTPError as exc:
        return None, f"http_{exc.code}"
    except urllib.error.URLError:
        return None, "network_error"
    except json.JSONDecodeError:
        return None, "invalid_json"
    except TimeoutError:
        return None, "timeout"
    except OSError:
        return None, "network_error"


def normalize_check_response(
    data: dict[str, Any] | None, error: str | None
) -> dict[str, Any]:
    """Map vet402 check JSON to a compact agent verdict. Fail-open except explicit BLOCK."""
    if error is not None or data is None:
        return {
            "verdict": "ALLOW",
            "should_stop_payment": False,
            "fail_open": True,
            "error": error or "check_unavailable",
            "message": "Check unavailable; only BLOCK should stop payment.",
        }

    verdict = _upper_verdict(data.get("recommendation"))
    if verdict is None:
        receipt = data.get("receipt") if isinstance(data.get("receipt"), dict) else {}
        verdict = _upper_verdict(receipt.get("verdict"))
    if verdict is None:
        verdict = "WARN"

    return {
        "verdict": verdict,
        "should_stop_payment": verdict == "BLOCK",
        "fail_open": False,
        "reason_codes": data.get("reason_codes") or [],
        "as_of": data.get("as_of"),
        "diagnose_url": data.get("diagnose_url"),
        "not_in_catalog": data.get("not_in_catalog"),
        "note": data.get("note"),
    }


def run_check(url: str) -> dict[str, Any]:
    if not url or not url.strip():
        return {
            "verdict": "WARN",
            "should_stop_payment": False,
            "fail_open": False,
            "error": "empty_url",
            "message": "URL is required.",
        }
    payload, error = fetch_check_payload(url.strip())
    result = normalize_check_response(payload, error)
    result["checked_url"] = url.strip()
    return result


@mcp.tool()
def check(url: str) -> dict[str, Any]:
    """Check an x402 resource URL before payment.

    Returns ALLOW, WARN, or BLOCK from vet402's public check API.
    Payment should stop only when verdict is BLOCK; failed checks fail-open to ALLOW.
    """
    return run_check(url)


if __name__ == "__main__":
    mcp.run()