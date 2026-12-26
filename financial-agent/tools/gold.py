"""Legacy gold price tool shim. Prefer `financial_agent.connectors.market.LiveMarketDataProvider`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.config import Settings  # noqa: E402
from financial_agent.connectors.market import LiveMarketDataProvider  # noqa: E402
from financial_agent.formatting import format_quote_line  # noqa: E402


def gold_price() -> str:
    quote = LiveMarketDataProvider(Settings()).fetch_gold()
    return format_quote_line(quote, persian=True)
