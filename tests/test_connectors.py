"""Tests for market data connectors, fallback behavior, numeric safety, and parallelism."""

from __future__ import annotations

import time
from typing import Any
from unittest.mock import MagicMock

import requests

from financial_agent.config import Settings
from financial_agent.connectors.http import parse_positive_float
from financial_agent.connectors.market import LiveMarketDataProvider


def _mock_response(status_code: int = 200, json_data: Any = None) -> MagicMock:
    resp = MagicMock(spec=requests.Response)
    resp.status_code = status_code
    if status_code >= 400:
        err = requests.HTTPError(response=resp)
        resp.raise_for_status.side_effect = err
    else:
        resp.raise_for_status.return_value = None
    resp.json.return_value = json_data
    return resp


def test_parse_positive_float_rejects_invalid_values() -> None:
    assert parse_positive_float(2650.5) == 2650.5
    assert parse_positive_float("96,420.25") == 96420.25
    assert parse_positive_float("NaN") is None
    assert parse_positive_float("inf") is None
    assert parse_positive_float(-10) is None
    assert parse_positive_float(0) is None
    assert parse_positive_float(True) is None
    assert parse_positive_float("not-a-number") is None


def test_gold_and_btc_fetch_success() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = [
        _mock_response(200, {"price": 2650.4}),
        _mock_response(200, {"price": 96420.0}),
    ]
    provider = LiveMarketDataProvider(Settings.model_validate({}), session=session)

    gold = provider.fetch_gold()
    btc = provider.fetch_btc()

    assert gold.status == "ok"
    assert gold.symbol == "XAU/USD"
    assert gold.price == 2650.4
    assert gold.unit == "troy_oz"

    assert btc.status == "ok"
    assert btc.symbol == "BTC/USD"
    assert btc.price == 96420.0
    assert btc.unit == "coin"


def test_gold_rejects_nan_price_safely() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_response(200, {"price": "NaN"})
    provider = LiveMarketDataProvider(Settings.model_validate({}), session=session)

    quote = provider.fetch_gold()
    assert quote.status == "unavailable"
    assert quote.price is None
    assert quote.error is not None


def test_usd_falls_back_to_env_when_frankfurter_returns_404() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.return_value = _mock_response(404, {"message": "not found"})
    settings = Settings.model_validate({"usd_to_toman": "70500"})
    provider = LiveMarketDataProvider(settings, session=session)

    quote = provider.fetch_usd()
    assert quote.status == "fallback"
    assert quote.symbol == "USD/TOMAN"
    assert quote.currency == "TOMAN"
    assert quote.price == 70500.0
    assert quote.source == "env:USD_TO_TOMAN"
    assert quote.error is not None


def test_usd_returns_error_when_frankfurter_fails_and_no_fallback() -> None:
    session = MagicMock(spec=requests.Session)
    session.get.side_effect = requests.Timeout("timed out")
    provider = LiveMarketDataProvider(Settings.model_validate({}), session=session)

    quote = provider.fetch_usd()
    assert quote.status == "error"
    assert quote.price is None
    assert quote.error == "Request timed out."


def test_fetch_many_executes_concurrently() -> None:
    session = MagicMock(spec=requests.Session)

    def slow_get(url: str, timeout: float) -> MagicMock:
        time.sleep(0.15)
        if "XAU" in url:
            return _mock_response(200, {"price": 2650.0})
        if "BTC" in url:
            return _mock_response(200, {"price": 96000.0})
        return _mock_response(200, {"rates": {"IRR": 42000.0}})

    session.get.side_effect = slow_get
    provider = LiveMarketDataProvider(Settings.model_validate({}), session=session)

    started = time.perf_counter()
    quotes = provider.fetch_many(["gold", "usd", "btc"])
    elapsed = time.perf_counter() - started

    assert set(quotes.keys()) == {"gold", "usd", "btc"}
    # Sequential would take >= 0.45s; concurrent should complete well under 0.38s.
    assert elapsed < 0.38
