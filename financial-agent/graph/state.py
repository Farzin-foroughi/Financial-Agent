"""Legacy state shim. Prefer `from financial_agent.agent.state import FinancialState`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.agent.state import FinancialState  # noqa: E402

__all__ = ["FinancialState"]
