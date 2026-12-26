"""Financial Agent: LangGraph-based financial data and analysis assistant."""

from .agent.graph import build_graph
from .config import Settings, get_settings

__version__ = "0.2.0"

__all__ = ["Settings", "__version__", "build_graph", "get_settings"]
