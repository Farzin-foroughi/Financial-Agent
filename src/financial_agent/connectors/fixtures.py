"""Deterministic offline fixture quotes for --demo mode and testing."""

from __future__ import annotations

from datetime import UTC, datetime

from ..schemas import AssetQuote, AssetSymbol

# Clearly labeled static sample dataset for offline demos (not live market data).
DEMO_FIXTURE_TIMESTAMP = datetime(2025, 12, 1, 12, 0, 0, tzinfo=UTC)


def get_demo_quotes() -> dict[AssetSymbol, AssetQuote]:
    """Return a fresh copy of deterministic offline fixture quotes."""
    return {
        "gold": AssetQuote(
            asset="gold",
            symbol="XAU/USD",
            price=2650.40,
            currency="USD",
            unit="troy_oz",
            source="demo-fixture",
            status="ok",
            fetched_at=DEMO_FIXTURE_TIMESTAMP,
            is_demo=True,
        ),
        "usd": AssetQuote(
            asset="usd",
            symbol="USD/TOMAN",
            price=70500.0,
            currency="TOMAN",
            unit="unit",
            source="demo-fixture",
            status="fallback",
            fetched_at=DEMO_FIXTURE_TIMESTAMP,
            is_demo=True,
        ),
        "btc": AssetQuote(
            asset="btc",
            symbol="BTC/USD",
            price=96420.0,
            currency="USD",
            unit="coin",
            source="demo-fixture",
            status="ok",
            fetched_at=DEMO_FIXTURE_TIMESTAMP,
            is_demo=True,
        ),
    }
