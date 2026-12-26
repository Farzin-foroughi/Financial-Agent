"""Typed Pydantic schemas for quotes, analysis outputs, and API contracts."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

AssetSymbol = Literal["gold", "usd", "btc"]
IntentType = Literal["gold", "usd", "btc", "multi", "analysis", "general"]
QuoteStatus = Literal["ok", "fallback", "unavailable", "error"]


class AssetQuote(BaseModel):
    """Normalized market quote for a tracked asset."""

    asset: AssetSymbol
    symbol: str = Field(..., description="Normalized market pair, e.g. XAU/USD, USD/IRR, BTC/USD.")
    price: float | None = Field(default=None, description="Numeric market price if available.")
    currency: str = Field(..., description="Quote currency code or unit, e.g. USD, IRR, TOMAN.")
    unit: str = Field(default="unit", description="Asset quantity unit, e.g. troy_oz, coin, unit.")
    source: str = Field(..., description="Data provider identifier.")
    status: QuoteStatus = Field(default="ok")
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    is_demo: bool = Field(default=False)
    error: str | None = Field(default=None, description="Sanitized error summary if fetch failed.")

    @field_validator("price")
    @classmethod
    def _validate_price(cls, value: float | None) -> float | None:
        if value is None:
            return None
        if not math.isfinite(value) or value <= 0:
            raise ValueError("AssetQuote.price must be a positive finite number.")
        return value


class AnalysisOutput(BaseModel):
    """Structured financial analysis returned by the LLM or demo analyzer."""

    summary: str = Field(
        ..., min_length=1, description="Concise executive summary of the analysis."
    )
    key_points: list[str] = Field(
        default_factory=list,
        description="Key grounded observations from available market quotes.",
    )
    risks_and_caveats: list[str] = Field(
        default_factory=list,
        description="Data gaps, unit differences, volatility, or market caveats.",
    )
    disclaimer: str = Field(
        ...,
        min_length=1,
        description="Mandatory non-financial-advice disclaimer.",
    )


class AgentResult(BaseModel):
    """Complete typed response produced by a single agent run."""

    question: str
    intent: IntentType
    requested_assets: list[AssetSymbol] = Field(default_factory=list)
    quotes: dict[str, AssetQuote] = Field(default_factory=dict)
    analysis: str
    structured_analysis: AnalysisOutput | None = None
    disclaimer: str
    is_demo: bool = False
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    errors: list[str] = Field(default_factory=list)


class AskRequest(BaseModel):
    """HTTP request payload for POST /ask and POST /analyze."""

    thread_id: str = Field(
        default="default",
        min_length=1,
        max_length=128,
        description="Conversation/session identifier for checkpoint persistence.",
    )
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User financial question in English or Persian.",
    )
    demo: bool = Field(
        default=False,
        description="Run this request against offline demo fixtures without external API calls.",
    )

    @field_validator("thread_id", "question")
    @classmethod
    def _strip_and_require_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty or whitespace-only.")
        return cleaned


class AskResponse(BaseModel):
    """HTTP response payload for POST /ask and POST /analyze."""

    thread_id: str
    result: AgentResult


class ThreadStatusResponse(BaseModel):
    """HTTP response payload for GET /status/{thread_id}."""

    thread_id: str
    state: dict[str, object]


class HealthResponse(BaseModel):
    """HTTP response payload for GET /health."""

    status: Literal["ok"] = "ok"
    version: str
    demo_mode: bool
