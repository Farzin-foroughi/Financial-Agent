"""Tests for centralized Settings validation and security guardrails."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from financial_agent.config import Settings


def test_default_settings_do_not_require_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    settings = Settings.model_validate({})
    assert settings.openai_api_key is None
    assert settings.openai_model == "gpt-4o-mini"
    assert settings.cors_allow_credentials is False
    with pytest.raises(ValueError, match="OPENAI_API_KEY is not set"):
        settings.require_openai_api_key()


@pytest.mark.parametrize("raw_value", ["abc", "-100", "0", "NaN", "inf", "-inf"])
def test_invalid_usd_to_toman_rejected(raw_value: str) -> None:
    with pytest.raises(ValidationError, match="USD_TO_TOMAN"):
        Settings.model_validate({"usd_to_toman": raw_value})


def test_valid_usd_to_toman_with_commas() -> None:
    settings = Settings.model_validate({"usd_to_toman": "70,500"})
    assert settings.usd_to_toman == 70500.0


def test_cors_wildcard_with_credentials_rejected() -> None:
    with pytest.raises(ValidationError, match="cors_allow_credentials"):
        Settings.model_validate(
            {
                "cors_allow_origins": ["*"],
                "cors_allow_credentials": True,
            }
        )
