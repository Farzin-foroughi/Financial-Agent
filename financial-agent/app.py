"""Legacy CLI entrypoint shim. Prefer `financial-agent` or `python -m financial_agent`."""

from __future__ import annotations

import sys
from pathlib import Path

_SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from financial_agent.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
