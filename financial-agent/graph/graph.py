"""Legacy graph builder shim. Prefer `from financial_agent.agent.graph import build_graph`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.agent.graph import build_graph  # noqa: E402

__all__ = ["build_graph"]
