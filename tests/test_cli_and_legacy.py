"""Tests for CLI --demo/--json flags and backwards-compatible legacy shims."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from financial_agent.cli import main


def test_cli_demo_text_output(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--demo", "--question", "Compare gold and BTC"])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "DEMO MODE" in captured.out
    assert "Gold (XAU/USD troy oz)" in captured.out
    assert "Bitcoin (BTC/USD)" in captured.out
    assert "Disclaimer:" in captured.out


def test_cli_demo_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    exit_code = main(["--demo", "--json", "--question", "یک تحلیل اقتصادی بده"])
    captured = capsys.readouterr()

    assert exit_code == 0
    payload = json.loads(captured.out)
    assert payload["is_demo"] is True
    assert payload["intent"] == "analysis"
    assert set(payload["quotes"].keys()) == {"gold", "usd", "btc"}


def test_legacy_nodes_module_imports_without_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    legacy_nodes = Path(__file__).resolve().parent.parent / "financial-agent" / "graph" / "nodes.py"
    spec = importlib.util.spec_from_file_location("legacy_nodes_test", legacy_nodes)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert callable(module.detect_intent)
    assert callable(module.analyst_node)
