"""LangGraph StateGraph assembly and typed runner."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, cast

from langgraph.graph import END, START, StateGraph

from ..config import Settings, get_settings
from ..connectors.market import (
    DemoMarketDataProvider,
    LiveMarketDataProvider,
    MarketDataProvider,
)
from ..formatting import get_disclaimer
from ..schemas import AgentResult, AnalysisOutput, AssetQuote
from .llm import Analyzer, DemoAnalyzer, OpenAIAnalyzer
from .nodes import (
    make_analyst_node,
    make_detect_intent_node,
    make_parallel_collect_node,
    make_single_asset_node,
)
from .router import route_intent
from .state import FinancialState


def build_graph(
    *,
    settings: Settings | None = None,
    market_provider: MarketDataProvider | None = None,
    analyzer: Analyzer | None = None,
    checkpointer: Any | None = None,
    demo: bool | None = None,
) -> Any:
    """Build and compile the Financial Agent LangGraph workflow."""
    resolved_settings = settings or get_settings()
    use_demo = resolved_settings.demo_mode if demo is None else demo

    resolved_market: MarketDataProvider = market_provider or (
        DemoMarketDataProvider() if use_demo else LiveMarketDataProvider(resolved_settings)
    )
    resolved_analyzer: Analyzer = analyzer or (
        DemoAnalyzer() if use_demo else OpenAIAnalyzer(resolved_settings)
    )

    graph: StateGraph[FinancialState, Any, FinancialState, FinancialState] = StateGraph(
        FinancialState
    )

    graph.add_node("detect_intent", cast(Any, make_detect_intent_node(is_demo=use_demo)))
    graph.add_node("gold_node", cast(Any, make_single_asset_node("gold", resolved_market)))
    graph.add_node("usd_node", cast(Any, make_single_asset_node("usd", resolved_market)))
    graph.add_node("btc_node", cast(Any, make_single_asset_node("btc", resolved_market)))
    graph.add_node("parallel_collect", cast(Any, make_parallel_collect_node(resolved_market)))
    graph.add_node("analyst_node", cast(Any, make_analyst_node(resolved_analyzer)))

    graph.add_edge(START, "detect_intent")
    graph.add_conditional_edges(
        "detect_intent",
        route_intent,
        {
            "gold_node": "gold_node",
            "usd_node": "usd_node",
            "btc_node": "btc_node",
            "parallel_collect": "parallel_collect",
            "analyst_node": "analyst_node",
        },
    )

    graph.add_edge("gold_node", "analyst_node")
    graph.add_edge("usd_node", "analyst_node")
    graph.add_edge("btc_node", "analyst_node")
    graph.add_edge("parallel_collect", "analyst_node")
    graph.add_edge("analyst_node", END)

    if checkpointer is not None:
        return graph.compile(checkpointer=checkpointer)
    return graph.compile()


def state_to_agent_result(state: dict[str, Any]) -> AgentResult:
    """Convert raw LangGraph output state into a validated AgentResult."""
    raw_quotes = state.get("quotes") or {}
    quotes = {k: AssetQuote.model_validate(v) for k, v in raw_quotes.items()}

    raw_structured = state.get("structured_analysis")
    structured = AnalysisOutput.model_validate(raw_structured) if raw_structured else None

    raw_generated = state.get("generated_at")
    generated_at = (
        datetime.fromisoformat(raw_generated)
        if isinstance(raw_generated, str)
        else datetime.now(UTC)
    )
    question = str(state.get("question", ""))

    return AgentResult(
        question=question,
        intent=state.get("intent", "general"),
        requested_assets=list(state.get("requested_assets", [])),
        quotes=quotes,
        analysis=str(state.get("analysis", "")),
        structured_analysis=structured,
        disclaimer=str(state.get("disclaimer") or get_disclaimer(question)),
        is_demo=bool(state.get("is_demo", False)),
        generated_at=generated_at,
        errors=list(state.get("errors", [])),
    )


def run_agent(
    question: str,
    *,
    settings: Settings | None = None,
    market_provider: MarketDataProvider | None = None,
    analyzer: Analyzer | None = None,
    checkpointer: Any | None = None,
    thread_id: str | None = None,
    demo: bool | None = None,
) -> AgentResult:
    """Invoke the compiled Financial Agent graph and return a typed AgentResult."""
    compiled = build_graph(
        settings=settings,
        market_provider=market_provider,
        analyzer=analyzer,
        checkpointer=checkpointer,
        demo=demo,
    )
    config: dict[str, Any] | None = (
        {"configurable": {"thread_id": thread_id}} if thread_id and checkpointer else None
    )
    raw_state: dict[str, Any] = (
        compiled.invoke({"question": question}, config=config)
        if config is not None
        else compiled.invoke({"question": question})
    )
    return state_to_agent_result(raw_state)
