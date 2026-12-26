"""Multi-asset intent detection and LangGraph conditional routing."""

from __future__ import annotations

import re

from ..schemas import AssetSymbol, IntentType
from .state import FinancialState

_GOLD_KEYWORDS = ("طلا", "انس", "سکه", "gold", "xau")
_USD_KEYWORDS = ("دلار", "ارز", "تومان", "ریال", "usd", "irr", "toman", "dollar", "fx")
_BTC_KEYWORDS = (
    "بیت‌کوین",
    "بیت کوین",
    "بیتکوین",
    "بیت",
    "رمزارز",
    "کریپتو",
    "btc",
    "bitcoin",
    "crypto",
)
_ANALYSIS_KEYWORDS = (
    "تحلیل",
    "مقایسه",
    "بازار",
    "اقتصادی",
    "گزارش",
    "analysis",
    "analyze",
    "compare",
    "overview",
    "market",
    "summary",
)


def _contains_keyword(text: str, keywords: tuple[str, ...]) -> bool:
    lowered = text.lower()
    for kw in keywords:
        if kw.isascii():
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                return True
        elif kw in text:
            return True
    return False


def detect_intent_from_question(question: str | None) -> tuple[IntentType, list[AssetSymbol]]:
    """Classify a user question into an intent and ordered list of assets to fetch."""
    cleaned = (question or "").strip()
    if not cleaned:
        return "general", []

    matched_assets: list[AssetSymbol] = []
    if _contains_keyword(cleaned, _GOLD_KEYWORDS):
        matched_assets.append("gold")
    if _contains_keyword(cleaned, _USD_KEYWORDS):
        matched_assets.append("usd")
    if _contains_keyword(cleaned, _BTC_KEYWORDS):
        matched_assets.append("btc")

    wants_broad_analysis = _contains_keyword(cleaned, _ANALYSIS_KEYWORDS)

    if len(matched_assets) > 1:
        return "multi", matched_assets
    if len(matched_assets) == 1:
        asset = matched_assets[0]
        return asset, matched_assets
    if wants_broad_analysis:
        return "analysis", ["gold", "usd", "btc"]
    return "general", []


def route_intent(state: FinancialState) -> str:
    """Route from detect_intent to the appropriate data collection or analyst node."""
    intent = state.get("intent", "general")
    if intent == "gold":
        return "gold_node"
    if intent == "usd":
        return "usd_node"
    if intent == "btc":
        return "btc_node"
    if intent in ("multi", "analysis"):
        return "parallel_collect"
    return "analyst_node"
