"""Resilient HTTP client helpers with retries, exponential backoff, and numeric validation."""

from __future__ import annotations

import math
import re
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

RETRYABLE_STATUS_CODES = (429, 500, 502, 503, 504)
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x1f\x7f]")


def build_http_session(
    *,
    max_retries: int = 3,
    backoff_factor: float = 0.5,
    user_agent: str = "financial-agent/0.2.0",
) -> requests.Session:
    """Create a requests.Session configured with bounded exponential backoff retries."""
    session = requests.Session()
    retry = Retry(
        total=max_retries,
        connect=max_retries,
        read=max_retries,
        status=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=RETRYABLE_STATUS_CODES,
        allowed_methods=frozenset({"GET"}),
        respect_retry_after_header=True,
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update({"User-Agent": user_agent, "Accept": "application/json"})
    return session


def parse_positive_float(raw_value: Any) -> float | None:
    """Parse a positive finite float, rejecting NaN, infinity, booleans, and non-positive values."""
    if isinstance(raw_value, bool) or raw_value is None:
        return None
    try:
        numeric = float(str(raw_value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None
    if not math.isfinite(numeric) or numeric <= 0:
        return None
    return numeric


def sanitize_error_message(exc: Exception, *, max_length: int = 160) -> str:
    """Produce a safe, bounded error summary without leaking raw upstream payloads."""
    if isinstance(exc, requests.Timeout):
        return "Request timed out."
    if isinstance(exc, requests.HTTPError):
        status = exc.response.status_code if exc.response is not None else "unknown"
        return f"Upstream HTTP error (status {status})."
    if isinstance(exc, requests.RequestException):
        return "Network error while contacting upstream data provider."
    if isinstance(exc, ValueError):
        return "Upstream provider returned an invalid JSON or numeric payload."
    cleaned = _CONTROL_CHARS_RE.sub(" ", type(exc).__name__).strip()
    return f"Unexpected error ({cleaned[:max_length]})."
