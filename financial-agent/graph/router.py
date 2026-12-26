"""Legacy router shim. Prefer `from financial_agent.agent.router import route_intent`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.agent.router import detect_intent_from_question, route_intent  # noqa: E402

__all__ = ["detect_intent_from_question", "route_intent"]
