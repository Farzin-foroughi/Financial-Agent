"""Command-line interface for running the Financial Agent or starting the API server."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

import uvicorn

from . import __version__
from .agent.graph import run_agent
from .config import Settings
from .formatting import format_cli_report
from .logging_config import configure_logging

DEFAULT_QUESTION = "Give me a concise market overview of gold, USD, and Bitcoin."


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="financial-agent",
        description=(
            "LangGraph-powered financial analysis agent for Gold, USD, and Bitcoin. "
            "Use --demo to run offline with fixture data and no API keys."
        ),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "-q",
        "--question",
        default=DEFAULT_QUESTION,
        help="Question to analyze (English or Persian).",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run offline with deterministic fixture quotes and demo analyzer (no API key required).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="Print the full typed AgentResult as JSON.",
    )
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        default=None,
        help="Override log verbosity (default: from LOG_LEVEL env var or INFO).",
    )

    subparsers = parser.add_subparsers(dest="command")
    serve_parser = subparsers.add_parser("serve", help="Start the FastAPI HTTP server.")
    serve_parser.add_argument(
        "--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)."
    )
    serve_parser.add_argument("--port", type=int, default=8000, help="Bind port (default: 8000).")
    serve_parser.add_argument(
        "--reload", action="store_true", help="Enable auto-reload for development."
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    settings = Settings()
    configure_logging(level=args.log_level or settings.log_level, json_logs=settings.log_json)

    if args.command == "serve":
        uvicorn.run(
            "financial_agent.api.server:app",
            host=args.host,
            port=args.port,
            reload=args.reload,
        )
        return 0

    use_demo = bool(args.demo or settings.demo_mode)
    result = run_agent(args.question, settings=settings, demo=use_demo)

    if args.json_output:
        print(result.model_dump_json(indent=2))
    else:
        print(format_cli_report(result))

    return 0


if __name__ == "__main__":
    sys.exit(main())
