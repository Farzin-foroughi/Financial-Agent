"""FastAPI HTTP interface for the Financial Agent."""

from .server import app, create_app

__all__ = ["app", "create_app"]
