"""LangGraph node factories with dependency injection and stale-state isolation."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from ..connectors.market import MarketDataProvider
from ..formatting import get_disclaimer, is_persian_text
from ..schemas import AnalysisOutput, AssetQuote, AssetSymbol
from .llm import Analyzer
from .router import detect_intent_from_question
from .state import FinancialState

logger = logging.getLogger("financial_agent.agent.nodes")

NodeFn = Callable[[FinancialState], FinancialState]


def _render_analysis_text(output: AnalysisOutput, *, persian: bool) -> str:
    sections: list[str] = [output.summary.strip()]
    if output.key_points:
        heading = "نکات کلیدی:" if persian else "Key Points:"
        bullets = "\n".join(f"- {item}" for item in output.key_points)
        sections.append(f"{heading}\n{bullets}")
    if output.risks_and_caveats:
        heading = "ریسک‌ها و ملاحظات:" if persian else "Risks & Caveats:"
        bullets = "\n".join(f"- {item}" for item in output.risks_and_caveats)
        sections.append(f"{heading}\n{bullets}")
    return "\n\n".join(sections)


def make_detect_intent_node(*, is_demo: bool = False) -> NodeFn:
    """Create the entry node that classifies intent and resets per-turn transient state."""

    def detect_intent(state: FinancialState) -> FinancialState:
        question = state.get("question", "")
        intent, requested_assets = detect_intent_from_question(question)
        logger.info(
            "Detected intent=%s requested_assets=%s",
            intent,
            requested_assets,
            extra={"intent": intent, "is_demo": is_demo},
        )
        # Explicitly reset quotes and errors so MemorySaver never leaks stale prices across turns.
        return {
            "intent": intent,
            "requested_assets": requested_assets,
            "quotes": {},
            "errors": [],
            "analysis": "",
            "structured_analysis": None,
            "disclaimer": get_disclaimer(question),
            "is_demo": is_demo,
        }

    return detect_intent


def make_single_asset_node(
    asset: AssetSymbol,
    market_provider: MarketDataProvider,
) -> NodeFn:
    """Create a data-collection node for a single asset."""

    def fetch_single_asset(state: FinancialState) -> FinancialState:
        quote = market_provider.fetch_asset(asset)
        quotes = dict(state.get("quotes", {}))
        quotes[asset] = quote.model_dump(mode="json")
        errors = list(state.get("errors", []))
        if quote.error and quote.status in ("error", "unavailable"):
            errors.append(f"{asset}: {quote.error}")
        return {"quotes": quotes, "errors": errors}

    return fetch_single_asset


def make_parallel_collect_node(market_provider: MarketDataProvider) -> NodeFn:
    """Create a node that fetches all requested assets concurrently via ThreadPoolExecutor."""

    def parallel_collect(state: FinancialState) -> FinancialState:
        requested = state.get("requested_assets") or ["gold", "usd", "btc"]
        fetched = market_provider.fetch_many(requested)
        quotes: dict[str, dict[str, Any]] = {
            asset: quote.model_dump(mode="json") for asset, quote in fetched.items()
        }
        errors = list(state.get("errors", []))
        for asset, quote in fetched.items():
            if quote.error and quote.status in ("error", "unavailable"):
                errors.append(f"{asset}: {quote.error}")
        return {"quotes": quotes, "errors": errors}

    return parallel_collect


def make_analyst_node(analyzer: Analyzer) -> NodeFn:
    """Create the synthesis node that produces structured analysis with error boundaries."""

    def analyst_node(state: FinancialState) -> FinancialState:
        question = state.get("question", "")
        raw_quotes = state.get("quotes", {})
        quotes: dict[str, AssetQuote] = {
            key: AssetQuote.model_validate(val) for key, val in raw_quotes.items()
        }
        persian = is_persian_text(question)
        disclaimer = state.get("disclaimer") or get_disclaimer(question)
        errors = list(state.get("errors", []))

        try:
            structured = analyzer.analyze(question=question, quotes=quotes)
            rendered = _render_analysis_text(structured, persian=persian)
            return {
                "analysis": rendered,
                "structured_analysis": structured.model_dump(mode="json"),
                "disclaimer": structured.disclaimer or disclaimer,
                "generated_at": datetime.now(UTC).isoformat(),
                "errors": errors,
            }
        except Exception as exc:
            logger.exception("Analysis generation failed")
            error_summary = f"analyzer: {type(exc).__name__}"
            errors.append(error_summary)
            fallback_msg = (
                "خطا در تولید تحلیل اقتصادی. لطفاً تنظیمات کلید API یا اتصال شبکه را بررسی کنید."
                if persian
                else "Unable to generate financial analysis. Please verify your API key and network connectivity."
            )
            return {
                "analysis": fallback_msg,
                "structured_analysis": None,
                "disclaimer": disclaimer,
                "generated_at": datetime.now(UTC).isoformat(),
                "errors": errors,
            }

    return analyst_node
