# Contributing to Financial Agent

Contributions are welcome! Whether you are fixing a bug, adding a new market data connector, or improving documentation, please follow the workflow below.

## Local Development Setup

```bash
git clone https://github.com/Farzin-foroughi/Financial-Agent.git
cd Financial-Agent
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Running Checks Before Opening a PR

All pull requests must pass linting, formatting, type-checking, and deterministic offline tests:

```bash
ruff check src tests financial-agent
ruff format --check src tests financial-agent
mypy src tests
pytest -v
financial-agent --demo
```

## Guidelines

- **No live network calls in tests**: Mock HTTP sessions and LLM clients so CI runs deterministically without API keys.
- **Never commit secrets**: Keep `.env` untracked; document new variables in `.env.example` and `src/financial_agent/config.py`.
- **Typed interfaces**: Add Pydantic models and type annotations for all new public functions and connectors.
- **Financial safety**: Never present model outputs as financial advice or fabricate unavailable market quotes.
