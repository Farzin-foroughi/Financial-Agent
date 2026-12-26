"""Market data providers for Gold, USD/IRR-Toman, and Bitcoin with true parallel fetching."""

from __future__ import annotations

import logging
import time
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from typing import Protocol

import requests

from ..config import Settings
from ..schemas import AssetQuote, AssetSymbol
from .fixtures import get_demo_quotes
from .http import build_http_session, parse_positive_float, sanitize_error_message

logger = logging.getLogger("financial_agent.connectors.market")


class MarketDataProvider(Protocol):
    """Protocol for fetching normalized quotes for supported assets."""

    def fetch_asset(self, asset: AssetSymbol) -> AssetQuote: ...

    def fetch_many(self, assets: Sequence[AssetSymbol]) -> dict[AssetSymbol, AssetQuote]: ...


class DemoMarketDataProvider:
    """Offline deterministic provider using clearly labeled sample fixtures."""

    def fetch_asset(self, asset: AssetSymbol) -> AssetQuote:
        return get_demo_quotes()[asset]

    def fetch_many(self, assets: Sequence[AssetSymbol]) -> dict[AssetSymbol, AssetQuote]:
        quotes = get_demo_quotes()
        return {asset: quotes[asset] for asset in assets}


class LiveMarketDataProvider:
    """Live HTTP market data connector with retries, timeouts, fallback handling, and parallel I/O."""

    def __init__(
        self,
        settings: Settings,
        session: requests.Session | None = None,
    ) -> None:
        self._settings = settings
        self._session = session or build_http_session(
            max_retries=settings.http_max_retries,
            backoff_factor=settings.http_backoff_factor,
            user_agent=settings.http_user_agent,
        )

    def fetch_gold(self) -> AssetQuote:
        return self._fetch_gold_api_asset(
            asset="gold",
            symbol="XAU/USD",
            unit="troy_oz",
            url=self._settings.gold_api_url,
            source="gold-api.com",
        )

    def fetch_btc(self) -> AssetQuote:
        return self._fetch_gold_api_asset(
            asset="btc",
            symbol="BTC/USD",
            unit="coin",
            url=self._settings.btc_api_url,
            source="gold-api.com",
        )

    def fetch_usd(self) -> AssetQuote:
        """Fetch USD/IRR from Frankfurter and cleanly fall back to USD_TO_TOMAN if unavailable."""
        started = time.perf_counter()
        upstream_error: str | None = None

        try:
            response = self._session.get(
                self._settings.usd_api_url,
                timeout=self._settings.http_timeout_seconds,
            )
            response.raise_for_status()
            payload = response.json()
            rates = payload.get("rates") if isinstance(payload, dict) else None
            irr_price = parse_positive_float(rates.get("IRR")) if isinstance(rates, dict) else None
            if irr_price is not None:
                logger.info(
                    "Fetched USD/IRR quote from upstream",
                    extra={
                        "asset": "usd",
                        "status": "ok",
                        "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                    },
                )
                return AssetQuote(
                    asset="usd",
                    symbol="USD/IRR",
                    price=irr_price,
                    currency="IRR",
                    unit="unit",
                    source="frankfurter.dev",
                    status="ok",
                    fetched_at=datetime.now(UTC),
                )
            upstream_error = "Upstream FX feed did not return a valid IRR rate."
        except Exception as exc:
            upstream_error = sanitize_error_message(exc)
            logger.warning(
                "USD upstream fetch failed; checking USD_TO_TOMAN fallback: %s",
                upstream_error,
                extra={"asset": "usd", "status": "error"},
            )

        if self._settings.usd_to_toman is not None:
            logger.info(
                "Using configured USD_TO_TOMAN fallback rate",
                extra={"asset": "usd", "status": "fallback"},
            )
            return AssetQuote(
                asset="usd",
                symbol="USD/TOMAN",
                price=self._settings.usd_to_toman,
                currency="TOMAN",
                unit="unit",
                source="env:USD_TO_TOMAN",
                status="fallback",
                fetched_at=datetime.now(UTC),
                error=upstream_error,
            )

        return AssetQuote(
            asset="usd",
            symbol="USD/IRR",
            price=None,
            currency="IRR",
            unit="unit",
            source="frankfurter.dev",
            status="unavailable" if upstream_error is None else "error",
            fetched_at=datetime.now(UTC),
            error=upstream_error or "USD/IRR rate unavailable and USD_TO_TOMAN is not configured.",
        )

    def fetch_asset(self, asset: AssetSymbol) -> AssetQuote:
        if asset == "gold":
            return self.fetch_gold()
        if asset == "usd":
            return self.fetch_usd()
        if asset == "btc":
            return self.fetch_btc()
        raise ValueError(f"Unsupported asset: {asset}")

    def fetch_many(self, assets: Sequence[AssetSymbol]) -> dict[AssetSymbol, AssetQuote]:
        unique_assets: list[AssetSymbol] = list(dict.fromkeys(assets))
        if not unique_assets:
            return {}
        if len(unique_assets) == 1:
            asset = unique_assets[0]
            return {asset: self.fetch_asset(asset)}

        results: dict[AssetSymbol, AssetQuote] = {}
        max_workers = min(len(unique_assets), 4)
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {executor.submit(self.fetch_asset, asset): asset for asset in unique_assets}
            for future, asset in futures.items():
                results[asset] = future.result()
        return results

    def _fetch_gold_api_asset(
        self,
        *,
        asset: AssetSymbol,
        symbol: str,
        unit: str,
        url: str,
        source: str,
    ) -> AssetQuote:
        started = time.perf_counter()
        try:
            response = self._session.get(url, timeout=self._settings.http_timeout_seconds)
            response.raise_for_status()
            payload = response.json()
            price = (
                parse_positive_float(payload.get("price")) if isinstance(payload, dict) else None
            )
            if price is None:
                return AssetQuote(
                    asset=asset,
                    symbol=symbol,
                    price=None,
                    currency="USD",
                    unit=unit,
                    source=source,
                    status="unavailable",
                    fetched_at=datetime.now(UTC),
                    error="Upstream provider returned a missing or non-numeric price.",
                )
            logger.info(
                "Fetched %s quote from %s",
                symbol,
                source,
                extra={
                    "asset": asset,
                    "status": "ok",
                    "latency_ms": round((time.perf_counter() - started) * 1000, 1),
                },
            )
            return AssetQuote(
                asset=asset,
                symbol=symbol,
                price=price,
                currency="USD",
                unit=unit,
                source=source,
                status="ok",
                fetched_at=datetime.now(UTC),
            )
        except Exception as exc:
            error_msg = sanitize_error_message(exc)
            logger.warning(
                "Failed to fetch %s quote: %s",
                symbol,
                error_msg,
                extra={"asset": asset, "status": "error"},
            )
            return AssetQuote(
                asset=asset,
                symbol=symbol,
                price=None,
                currency="USD",
                unit=unit,
                source=source,
                status="error",
                fetched_at=datetime.now(UTC),
                error=error_msg,
            )
