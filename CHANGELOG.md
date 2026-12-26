# Changelog

All notable changes to this project are documented in this file.

## [0.2.0] - 2026-12-26

### Added
- Installable `src/financial_agent/` Python package configured via `pyproject.toml` with CLI entrypoint `financial-agent` (and `python -m financial_agent`).
- Deterministic offline `--demo` mode (CLI flag, `DEMO_MODE=true`, and per-request API `"demo": true`) using clearly labeled fixture quotes so visitors can test end-to-end in seconds without paid API keys.
- Centralized `pydantic-settings` configuration (`financial_agent.config.Settings`) with validation for `USD_TO_TOMAN`, `OPENAI_API_KEY`, timeouts, retries, and CORS safety.
- Typed Pydantic v2 schemas (`AssetQuote`, `AnalysisOutput`, `AgentResult`, `AskRequest`, `AskResponse`, `HealthResponse`) and structured LLM output support with graceful plain-text fallback.
- Resilient HTTP connector (`requests.Session` with exponential backoff retries for 429/5xx, `User-Agent`, timeouts, and finite positive float validation).
- Structured text/JSON logging (`financial_agent.logging_config`).
- `GET /health` endpoint and backwards-compatible `POST /analyze` alias alongside `POST /ask`.
- Bilingual (Persian/English) non-financial-advice disclaimers across prompts, CLI output, API responses, and README.
- Deterministic unit and integration test suite (`tests/`) with zero live API calls required.
- GitHub Actions CI workflow (lint, format check, mypy, pytest, demo smoke test, basic secret hygiene check), issue/PR templates, `.gitignore`, `.env.example`, `CONTRIBUTING.md`, and `LICENSE`.

### Fixed
- **Unreachable `USD_TO_TOMAN` fallback**: `tools/usd.py` previously called `response.raise_for_status()` inside a single `try/except`, skipping the `USD_TO_TOMAN` fallback whenever Frankfurter returned HTTP 404/422 for unsupported `IRR`. Now falls back cleanly and marks `status="fallback"`.
- **Import-time OpenAI crash**: `ChatOpenAI` is now lazily instantiated at invocation time rather than module import time.
- **Sequential "parallel" collection**: `parallel_collect` now uses `ThreadPoolExecutor` for true concurrent multi-asset HTTP fetching.
- **Multi-asset intent truncation**: Questions mentioning multiple assets (e.g., `"تحلیل طلا و بیت‌کوین"`) now route to `parallel_collect` with all matched assets instead of dropping everything after the first keyword.
- **Stale checkpoint bleed**: `detect_intent` resets `quotes` and `errors` each turn so `MemorySaver` never feeds stale prices from earlier turns into new answers.
- **Event-loop blocking in FastAPI**: Synchronous graph calls now execute via `run_in_threadpool`.
- **CORS misconfiguration**: Replaced unsafe `allow_origins=["*"]` + `allow_credentials=True` with explicit configurable origins and a startup validator rejecting credentialed wildcards.
- **Prompt injection hardening**: Separated system/user messages, sanitized control characters, serialized market quotes as strict JSON inside `<market_data_json>` delimiters, and sanitized upstream error strings.
- **Modern LangGraph edges**: Replaced legacy `set_entry_point` / `set_finish_point` with `START` and `END` edges.

### Migration Notes (from 0.1.0)
- **Canonical imports**: Prefer `from financial_agent import build_graph` and `uvicorn financial_agent.api.server:app` (or `financial-agent serve`). Legacy modules under `financial-agent/` remain as thin backwards-compatible shims for 0.2.x.
- **API response shape**: `POST /ask` (and `POST /analyze`) now returns `{"thread_id": "...", "result": <AgentResult>}` with typed `quotes`, `analysis`, `structured_analysis`, and `disclaimer` fields instead of raw untyped state strings.
- **CORS origins**: If you relied on wildcard CORS in local development, set `CORS_ALLOW_ORIGINS=["http://localhost:3000"]` (or `["*"]` with `CORS_ALLOW_CREDENTIALS=false`) in `.env`.

## [0.1.0] - 2025-12-07
- Initial LangGraph prototype with Gold, USD, and Bitcoin tools and FastAPI server.
