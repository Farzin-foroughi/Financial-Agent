"""FastAPI server exposing the Financial Agent over HTTP."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.memory import MemorySaver

from .. import __version__
from ..agent.graph import build_graph, state_to_agent_result
from ..agent.llm import Analyzer
from ..config import Settings, get_settings
from ..connectors.market import MarketDataProvider
from ..logging_config import configure_logging
from ..schemas import AskRequest, AskResponse, HealthResponse, ThreadStatusResponse

logger = logging.getLogger("financial_agent.api.server")


def create_app(
    *,
    settings: Settings | None = None,
    market_provider: MarketDataProvider | None = None,
    analyzer: Analyzer | None = None,
) -> FastAPI:
    """Create a configured FastAPI application with non-blocking graph execution."""
    resolved_settings = settings or get_settings()
    configure_logging(level=resolved_settings.log_level, json_logs=resolved_settings.log_json)

    application = FastAPI(
        title="Financial Agent API",
        version=__version__,
        description=(
            "LangGraph-powered financial market data and analysis API for Gold, USD, and Bitcoin. "
            "For informational purposes only — not financial advice."
        ),
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_allow_origins,
        allow_credentials=resolved_settings.cors_allow_credentials,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    checkpointer = MemorySaver()
    live_graph = build_graph(
        settings=resolved_settings,
        market_provider=market_provider,
        analyzer=analyzer,
        checkpointer=checkpointer,
        demo=resolved_settings.demo_mode,
    )
    demo_graph = (
        live_graph
        if resolved_settings.demo_mode
        else build_graph(
            settings=resolved_settings,
            checkpointer=checkpointer,
            demo=True,
        )
    )

    async def _execute_query(payload: AskRequest) -> AskResponse:
        target_graph = demo_graph if payload.demo else live_graph
        config: dict[str, Any] = {"configurable": {"thread_id": payload.thread_id}}
        raw_state: dict[str, Any] = await run_in_threadpool(
            target_graph.invoke,
            {"question": payload.question},
            config,
        )
        result = state_to_agent_result(raw_state)
        logger.info(
            "Handled API request",
            extra={
                "thread_id": payload.thread_id,
                "intent": result.intent,
                "is_demo": result.is_demo,
            },
        )
        return AskResponse(thread_id=payload.thread_id, result=result)

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            version=__version__,
            demo_mode=resolved_settings.demo_mode,
        )

    @application.post("/ask", response_model=AskResponse, tags=["agent"])
    async def ask(data: AskRequest) -> AskResponse:
        return await _execute_query(data)

    @application.post("/analyze", response_model=AskResponse, tags=["agent"])
    async def analyze(data: AskRequest) -> AskResponse:
        """Backwards-compatible alias for POST /ask."""
        return await _execute_query(data)

    @application.get("/status/{thread_id}", response_model=ThreadStatusResponse, tags=["agent"])
    async def status(thread_id: str) -> ThreadStatusResponse:
        config: dict[str, Any] = {"configurable": {"thread_id": thread_id}}
        snapshot = await run_in_threadpool(live_graph.get_state, config)
        if snapshot is None or not snapshot.values:
            raise HTTPException(status_code=404, detail=f"No state found for thread '{thread_id}'.")
        return ThreadStatusResponse(thread_id=thread_id, state=dict(snapshot.values))

    return application


app = create_app()
