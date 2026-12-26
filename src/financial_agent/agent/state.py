"""LangGraph state definition for the Financial Agent."""

from __future__ import annotations

from typing import Any, TypedDict

from ..schemas import AssetSymbol, IntentType


class FinancialState(TypedDict, total=False):
    """Typed state passed between LangGraph nodes."""

    question: str
    intent: IntentType
    requested_assets: list[AssetSymbol]
    quotes: dict[str, dict[str, Any]]
    analysis: str
    structured_analysis: dict[str, Any] | None
    disclaimer: str
    is_demo: bool
    generated_at: str
    errors: list[str]
