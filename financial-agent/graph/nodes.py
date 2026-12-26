"""Legacy nodes shim. Prefer `financial_agent.agent.nodes` node factories."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.agent.llm import OpenAIAnalyzer  # noqa: E402
from financial_agent.agent.nodes import (  # noqa: E402
    make_analyst_node,
    make_detect_intent_node,
    make_parallel_collect_node,
    make_single_asset_node,
)
from financial_agent.agent.state import FinancialState  # noqa: E402
from financial_agent.config import get_settings  # noqa: E402
from financial_agent.connectors.market import LiveMarketDataProvider  # noqa: E402

detect_intent = make_detect_intent_node()


def gold_node(state: FinancialState) -> FinancialState:
    return make_single_asset_node("gold", LiveMarketDataProvider(get_settings()))(state)


def usd_node(state: FinancialState) -> FinancialState:
    return make_single_asset_node("usd", LiveMarketDataProvider(get_settings()))(state)


def btc_node(state: FinancialState) -> FinancialState:
    return make_single_asset_node("btc", LiveMarketDataProvider(get_settings()))(state)


def parallel_data_collection(state: FinancialState) -> FinancialState:
    return make_parallel_collect_node(LiveMarketDataProvider(get_settings()))(state)


def analyst_node(state: FinancialState) -> FinancialState:
    return make_analyst_node(OpenAIAnalyzer(get_settings()))(state)


__all__ = [
    "analyst_node",
    "btc_node",
    "detect_intent",
    "gold_node",
    "parallel_data_collection",
    "usd_node",
]
