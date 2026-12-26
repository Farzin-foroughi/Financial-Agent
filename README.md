# Financial Agent

**A production-hardened, bilingual (English & Persian) LangGraph agent that fetches Gold (`XAU/USD`), USD (`USD/IRR` / `USD/TOMAN`), and Bitcoin (`BTC/USD`) market data in parallel and synthesizes structured economic analysis via CLI or FastAPI.**

Try it in under 60 seconds with `--demo` mode — zero API keys or paid accounts required.

[![CI](https://github.com/Farzin-foroughi/Financial-Agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Farzin-foroughi/Financial-Agent/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Why This Repo?

- **True parallel market collection**: Multi-asset and overview queries fetch Gold, USD, and Bitcoin concurrently via `ThreadPoolExecutor` with bounded timeouts and exponential backoff retries.
- **Typed, structured outputs**: Pydantic v2 schemas (`AssetQuote`, `AnalysisOutput`, `AgentResult`) with UTC timestamps, unit normalization (`troy_oz`, `coin`, `IRR`/`TOMAN`), and prompt-injection delimiters.
- **Instant offline demo**: Run `--demo` (CLI) or `"demo": true` (API) against deterministic fixture data without an OpenAI key.
- **Safe session memory**: LangGraph `MemorySaver` checkpoints per `thread_id` while resetting transient quotes each turn to prevent stale-price bleed.

## Architecture

```mermaid
flowchart LR
    U["User Query (CLI / FastAPI)"] --> DI["detect_intent<br/>(Reset transient state + multi-asset routing)"]
    DI -->|gold| G["gold_node<br/>(XAU/USD)"]
    DI -->|usd| USD["usd_node<br/>(USD/IRR + USD_TO_TOMAN fallback)"]
    DI -->|btc| B["btc_node<br/>(BTC/USD)"]
    DI -->|multi / analysis| P["parallel_collect<br/>(ThreadPoolExecutor)"]
    DI -->|general| A["analyst_node<br/>(Structured LLM or DemoAnalyzer)"]
    G --> A
    USD --> A
    B --> A
    P --> A
    A --> R["Typed AgentResult + Disclaimer"]
```

## Quickstart (< 60 Seconds, No API Key Required)

```bash
git clone https://github.com/Farzin-foroughi/Financial-Agent.git
cd Financial-Agent
pip install -e .
financial-agent --demo --question "Compare gold, USD, and Bitcoin"
```

### Live Mode (OpenAI + Live Market Feeds)

```bash
cp .env.example .env
# Add your OPENAI_API_KEY (and optional USD_TO_TOMAN fallback) to .env
financial-agent --question "یک تحلیل اقتصادی بده"
```

## Example Queries & Sample Outputs

### 1. Offline Demo Mode (English)

```bash
financial-agent --demo --question "Compare gold and bitcoin"
```

```text
[DEMO MODE — Offline fixture quotes, not live market data]

Market Snapshot:
  - Gold (XAU/USD troy oz): 2,650.40 USD [DEMO FIXTURE]
  - Bitcoin (BTC/USD): 96,420.00 USD [DEMO FIXTURE]

Demo analysis: Reviewed 2 asset snapshot(s) from the offline demo fixture dataset. Cross-asset comparisons should account for quote currency and unit differences before drawing market conclusions.

Key Points:
- Gold (XAU/USD troy oz): 2,650.40 USD [DEMO FIXTURE]
- Bitcoin (BTC/USD): 96,420.00 USD [DEMO FIXTURE]

Risks & Caveats:
- All prices shown in --demo mode are static offline fixtures, not live market quotes.
- Gold (XAU/USD) is quoted per troy ounce in USD; USD/TOMAN represents a fallback unit.

Disclaimer: This output is for informational and educational purposes only and does not constitute financial, investment, tax, or legal advice.
```

### 2. Offline Demo Mode (Persian, JSON Output)

```bash
financial-agent --demo --json --question "یک تحلیل اقتصادی بده"
```

Returns a typed `AgentResult` JSON object containing `intent: "analysis"`, normalized `quotes` (`gold`, `usd`, `btc`), `structured_analysis`, and a Persian `disclaimer`.

### 3. FastAPI Server

Start the server:

```bash
financial-agent serve --host 127.0.0.1 --port 8000
# or: uvicorn financial_agent.api.server:app --reload
```

Send a request (works with `POST /ask` or legacy alias `POST /analyze`):

```bash
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"thread_id": "demo-session", "question": "یک تحلیل اقتصادی بده", "demo": true}'
```

Other endpoints:
- `GET /health` — liveness & mode check
- `GET /status/{thread_id}` — inspect latest checkpointed state (`404` if unknown)

## Configuration (`.env.example`)

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `OPENAI_API_KEY` | *(unset)* | Required for live LLM analysis; omitted in `--demo` mode |
| `OPENAI_MODEL` | `gpt-4o-mini` | OpenAI chat model name |
| `USD_TO_TOMAN` | *(unset)* | Positive numeric fallback rate when Frankfurter lacks `IRR` |
| `HTTP_TIMEOUT_SECONDS` | `10` | Per-request market API timeout |
| `HTTP_MAX_RETRIES` | `3` | Retry count for transient `429`/`5xx` HTTP errors |
| `CORS_ALLOW_ORIGINS` | `["http://localhost:3000", "http://127.0.0.1:3000"]` | Allowed browser origins (wildcard `*` rejected if credentials enabled) |
| `DEMO_MODE` | `false` | Force offline fixture mode globally |
| `LOG_LEVEL` / `LOG_JSON` | `INFO` / `false` | Structured text or JSON logging |

## Development & Testing

```bash
pip install -e ".[dev]"
ruff check src tests financial-agent
ruff format --check src tests financial-agent
mypy src tests
pytest -v
```

## Roadmap

- [ ] Add pluggable FX / Iranian market data connectors with explicit spread & unit metadata
- [ ] Add historical OHLCV lookback and volatility metrics for multi-day trend context
- [ ] Add optional Redis/SQLite LangGraph checkpointer for multi-worker API deployments
- [ ] Add streaming SSE endpoint (`POST /ask/stream`) for incremental UI rendering

## Disclaimer

> **Not Financial Advice:** Financial Agent is an educational and informational software project. Market quotes may be delayed, unavailable, fallback-configured, or static demo fixtures, and LLM-generated commentary can be incomplete or inaccurate. Nothing produced by this repository constitutes financial, investment, trading, tax, or legal advice. Always verify live market data from official sources and consult a qualified professional before making financial decisions.

## Contributing & Changelog

- See [CONTRIBUTING.md](CONTRIBUTING.md) for local setup and PR guidelines.
- See [CHANGELOG.md](CHANGELOG.md) for release history and migration notes from `0.1.0`.
- Licensed under the [MIT License](LICENSE).
