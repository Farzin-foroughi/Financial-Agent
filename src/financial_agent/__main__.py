"""Allow invoking the package via `python -m financial_agent`."""

from __future__ import annotations

import sys

from .cli import main

if __name__ == "__main__":
    sys.exit(main())
