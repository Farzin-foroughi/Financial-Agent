"""Centralized configuration and environment validation."""

from __future__ import annotations

import math
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # LLM configuration
    openai_api_key: SecretStr | None = Field(
        default=None,
        description="OpenAI API key (not required when running in --demo mode).",
    )
    openai_model: str = Field(
        default="gpt-4o-mini",
        min_length=1,
        description="OpenAI chat model identifier.",
    )
    openai_base_url: str | None = Field(
        default=None,
        description="Optional OpenAI-compatible API base URL.",
    )
    llm_temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    llm_timeout_seconds: float = Field(default=30.0, gt=0.0, le=300.0)
    llm_max_retries: int = Field(default=2, ge=0, le=10)

    # Market data endpoints & HTTP resilience
    gold_api_url: str = Field(default="https://api.gold-api.com/price/XAU")
    btc_api_url: str = Field(default="https://api.gold-api.com/price/BTC")
    usd_api_url: str = Field(default="https://api.frankfurter.dev/latest?from=USD&to=IRR")
    usd_to_toman: float | None = Field(
        default=None,
        description="Optional fallback USD/Toman exchange rate when upstream IRR feed is unavailable.",
    )
    http_timeout_seconds: float = Field(default=10.0, gt=0.0, le=120.0)
    http_max_retries: int = Field(default=3, ge=0, le=10)
    http_backoff_factor: float = Field(default=0.5, ge=0.0, le=30.0)
    http_user_agent: str = Field(default="financial-agent/0.2.0")

    # API & security configuration
    cors_allow_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"],
        description="Allowed CORS origins. Avoid '*' when cors_allow_credentials is True.",
    )
    cors_allow_credentials: bool = Field(default=False)

    # Runtime & observability
    demo_mode: bool = Field(
        default=False,
        description="Run with deterministic offline fixture quotes and demo analyzer.",
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(default="INFO")
    log_json: bool = Field(default=False)

    @field_validator("usd_to_toman", mode="before")
    @classmethod
    def _validate_usd_to_toman(cls, value: object) -> float | None:
        if value is None or (isinstance(value, str) and not value.strip()):
            return None
        try:
            numeric = float(str(value).replace(",", "").strip())
        except ValueError as exc:
            raise ValueError("USD_TO_TOMAN must be a positive finite number.") from exc
        if not math.isfinite(numeric) or numeric <= 0:
            raise ValueError("USD_TO_TOMAN must be a positive finite number.")
        return numeric

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def _empty_key_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @model_validator(mode="after")
    def _validate_cors_security(self) -> Settings:
        if self.cors_allow_credentials and "*" in self.cors_allow_origins:
            raise ValueError(
                "Invalid CORS configuration: cors_allow_credentials=True cannot be combined "
                "with wildcard '*' in cors_allow_origins."
            )
        return self

    def require_openai_api_key(self) -> str:
        """Return the configured OpenAI API key or raise a clear configuration error."""
        if self.openai_api_key is None or not self.openai_api_key.get_secret_value().strip():
            raise ValueError(
                "OPENAI_API_KEY is not set. Set OPENAI_API_KEY in your environment or .env file, "
                "or run with --demo / DEMO_MODE=true for offline mode."
            )
        return self.openai_api_key.get_secret_value()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
