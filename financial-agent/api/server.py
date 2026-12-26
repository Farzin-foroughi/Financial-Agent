"""Legacy FastAPI server shim. Prefer `uvicorn financial_agent.api.server:app`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.api.server import app, create_app  # noqa: E402

__all__ = ["app", "create_app"]
