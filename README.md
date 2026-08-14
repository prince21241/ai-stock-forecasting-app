# Stock Agent Ops

**AI-Driven Forecasting & Multi-Agent Platform — Phase 5 research console**

Stock Agent Ops is a modular full-stack application for synchronizing Alpha Vantage daily stock
prices, storing them idempotently in SQLite, serving them through FastAPI, optionally caching reads
in Redis, and displaying stored data, experimental forecasts, and ticker-specific news in a React
dashboard.

Phases 2–3 cover user-triggered walk-forward forecasting, sentiment features, multi-horizon
targets, conformal intervals, ensembles, watchlist ranking, and portfolio simulation. Phase 4 adds
a 7-day open/close path on the chart, deterministic financial research reports, optional LSTM
timing (`pip install -e ".[lstm]"`), richer experiment comparison, context sync for SPY/QQQ/VIX,
and optional Clerk JWT verification on mutating API routes when `CLERK_JWKS_URL` is set. Phase 5
fixes watchlist ranking for unavailable symbols and adds an optional LLM research brief
(`LLM_PROVIDER` + `LLM_API_KEY`) that summarizes the deterministic report only. Phase 6 adds
free-tier providers (`groq`, `gemini`, `openrouter`) plus clearer quota/rate-limit messages.
Phase 7 adds a watchlist rank explainer, risk-note rewrite, news digest, and ask-the-report Q&A,
all grounded in app data only. Multi-agent orchestration, MLflow, Feast, Kubernetes, Terraform,
and managed AWS infrastructure are not implemented.

## Architecture and stack

The React/Vite dashboard calls a FastAPI API. Synchronization requests fetch `TIME_SERIES_DAILY` data from Alpha Vantage, normalize prices as decimal values, and upsert them into SQLite. Read responses are cached in Redis for five minutes when Redis is available; Redis failures do not block SQLite reads. The dashboard uses a teal ops console layout with watchlist favorites (Clerk metadata when signed in), live health status, forecast signal/horizons panels, a chart with prediction range plus optional 7-day path, financial reports, and watchlist rank/portfolio/experiments controls. See [docs/architecture.md](docs/architecture.md).

- Python 3.12, FastAPI, Pydantic v2, HTTPX, LightGBM
- SQLAlchemy 2 async, aiosqlite, SQLite, Alembic
- Redis 7
- React 19, TypeScript, Vite
- pytest, pytest-asyncio, Ruff
- Docker Compose

## Folder structure

```text
.
├── backend/                 FastAPI application, migration, and tests
│   ├── app/
│   │   ├── api/             Thin HTTP routes
│   │   ├── core/            Configuration, exceptions, logging
│   │   ├── db/              SQLAlchemy session and model
│   │   ├── repositories/    Persistence queries and upserts
│   │   ├── schemas/         Pydantic contracts
│   │   ├── services/        Ingestion, caching, orchestration
│   │   └── utils/           Symbol validation
│   ├── migrations/          Alembic migration history
│   └── tests/               Isolated backend test suite
├── frontend/                React/Vite dashboard
├── docs/                    Architecture and roadmap
├── docker-compose.yml
└── Makefile
```

## Prerequisites

For the recommended no-Docker path, install Python 3.12, Node.js 22+, and npm. SQLite is included with Python and needs no database server. Redis is optional; without it, the API reads directly from SQLite and health reports a degraded cache status.

Create a free Alpha Vantage API key at [Alpha Vantage](https://www.alphavantage.co/support/#api-key). Never commit the key.

## Environment setup

Copy the example file and replace only the placeholder key:

```bash
cp .env.example .env
```

On PowerShell:

```powershell
Copy-Item .env.example .env
```

Set `ALPHA_VANTAGE_API_KEY` in `.env`. Docker Compose supplies safe local defaults for all other values and automatically reads `.env` when present. The key is never logged. `.env` is ignored by Git.

## Run locally without Docker (recommended)

From the repository root, install the backend and apply the SQLite migration:

```powershell
backend\.venv\Scripts\python.exe -m pip install -e ".\backend[dev]"
backend\.venv\Scripts\python.exe -m alembic -c backend\alembic.ini upgrade head
```

Start the backend in the first PowerShell window:

```powershell
backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload --port 8000
```

Start the frontend in a second PowerShell window:

```powershell
Set-Location frontend
npm.cmd install
npm.cmd run dev
```

Redis is not required for this workflow. If it is not running, `/health` reports `degraded` while stock synchronization and SQLite reads continue to work.

## Run with Docker

```bash
docker compose up --build
```

Open:

- Dashboard: <http://localhost:5173>
- API docs: <http://localhost:8000/docs>
- Health: <http://localhost:8000/api/v1/health>

The backend applies Alembic migrations and starts Uvicorn. When Compose is used, SQLite data persists in the `sqlite_data` named volume.

Stop the system with `docker compose down`. Use `make up`, `make down`, or `make logs` as shortcuts where Make is available.

## Local backend development

From `backend/`:

```bash
python -m venv .venv
# Activate the environment, then:
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

The default local database is `stock_agent_ops.db`. The file, its journal files, and `.env` are ignored by Git.

Database migration commands:

```bash
alembic upgrade head
alembic downgrade -1
alembic current
```

Inside Docker, use `make migrate` or `docker compose run --rm backend alembic upgrade head`.

## Local frontend development

From `frontend/`:

```bash
npm install
npm run dev
```

Vite reads `VITE_API_BASE_URL`; the local default is `http://localhost:8000/api/v1`.

## API examples

```bash
curl http://localhost:8000/api/v1/health
curl -X POST http://localhost:8000/api/v1/stocks/AAPL/sync
curl "http://localhost:8000/api/v1/stocks/AAPL?limit=100&order=desc"
curl http://localhost:8000/api/v1/stocks/AAPL/latest
curl -X POST http://localhost:8000/api/v1/forecasts/AAPL/train
curl http://localhost:8000/api/v1/forecasts/AAPL/latest
curl "http://localhost:8000/api/v1/forecasts/AAPL/history?limit=10"
curl -X POST http://localhost:8000/api/v1/forecasts/rank -H "Content-Type: application/json" -d "{\"symbols\":[\"AAPL\",\"MSFT\"],\"retrain\":false}"
curl -X POST http://localhost:8000/api/v1/forecasts/retrain -H "Content-Type: application/json" -d "{\"symbols\":[\"AAPL\"]}"
curl -X POST http://localhost:8000/api/v1/forecasts/portfolio -H "Content-Type: application/json" -d "{\"symbols\":[\"AAPL\",\"MSFT\"],\"transaction_cost_bps\":5}"
curl "http://localhost:8000/api/v1/forecasts/experiments?limit=20"
curl "http://localhost:8000/api/v1/forecasts/AAPL/report"
curl -X POST http://localhost:8000/api/v1/forecasts/AAPL/ask-report -H "Content-Type: application/json" -d "{\"question\":\"What is the signal status?\"}"
curl -X POST http://localhost:8000/api/v1/stocks/sync-context
curl "http://localhost:8000/api/v1/news/AAPL?limit=10"
```

Daily sync defaults to Alpha Vantage `outputsize=full` (`ALPHA_VANTAGE_OUTPUTSIZE`) so walk-forward
evaluation can use longer histories than the compact ~100-bar feed. Training also builds a **7-day
open/close path**, optional **LSTM transfer-learning timing** when PyTorch is installed
(`pip install -e ".[lstm]"`), and a deterministic **financial report** endpoint. Optionally set
`LLM_PROVIDER` to `groq`, `gemini`, `openrouter`, `openai`, or `anthropic` plus `LLM_API_KEY`
(and optional `LLM_MODEL`) to add a real LLM research brief that summarizes that deterministic
report — never invents metrics. Groq and Gemini free tiers work without paid OpenAI credits.
Leave `LLM_MODEL` empty to use the provider default. The same provider also powers the
watchlist rank explainer, risk notes, news digest, and `POST /forecasts/{symbol}/ask-report`
Q&A. Context
helpers sync `SPY`/`QQQ`/`VIX` via `POST /stocks/sync-context`. When `CLERK_JWKS_URL` is set,
mutating forecast/stock routes require a Clerk Bearer JWT; leave it empty for local educational mode.

### Deploy with Docker

```bash
docker compose up --build
```

This starts Redis, the FastAPI backend (migrates on container start), and the Vite frontend preview.
Set `ALPHA_VANTAGE_API_KEY` and `VITE_CLERK_PUBLISHABLE_KEY` in `.env` before building. For enforced
API auth, also set `CLERK_JWKS_URL` to your Clerk JWKS endpoint.

The list endpoint also accepts ISO `start_date` and `end_date`. `limit` must be 1–5000. Supported symbols contain 1–15 letters, digits, periods, or hyphens.

## Quality checks

From `backend/`:

```bash
python -m pytest
python -m ruff check .
```

From `frontend/`:

```bash
npm run typecheck
npm run build
```

Tests use an in-memory SQLite database and mocks; they need no production database, Redis server, Alpha Vantage key, or external network.

Validate Compose configuration with `docker compose config`.

## Troubleshooting

- **Sync reports a missing key:** set a real `ALPHA_VANTAGE_API_KEY` in `.env` and recreate the backend container.
- **HTTP 429:** Alpha Vantage has throttled the key. Wait for the provider window to reset.
- **No stored records (404):** synchronize the symbol first and verify that the expected `stock_agent_ops.db` file is in use.
- **Forecast 500 / missing column:** run `alembic upgrade head` from `backend/` so the repo-root SQLite file gets migration `0008+` (path and transfer-learning columns).
- **Redis shows unavailable:** reads continue from SQLite. Start Redis only if local caching is desired.
- **Port already in use:** stop the conflicting local service or change the published host-side port.
- **Database startup failure:** rerun `alembic upgrade head` and confirm the project directory is writable.

## Current limitations

- Only Alpha Vantage daily adjusted-independent OHLCV ingestion is supported.
- Provider history and request frequency depend on the Alpha Vantage plan.
- Clerk signs users into the React dashboard. When `CLERK_JWKS_URL` is set, mutating stock/forecast
  routes require a valid Bearer JWT; leave it empty for local educational mode. Streaming updates
  and background scheduling are not implemented.
- Synchronization is user-triggered and runs within the HTTP request.
- The dashboard loads up to 5000 stored daily bars for the candlestick chart, with 1D through ALL
  range controls including full-history view.
- News availability, depth, sentiment labels, and request frequency depend on Alpha Vantage.
  When LLM is configured, `GET /news/{symbol}` also returns an AI summary of fetched headlines.
- Optional LSTM timing requires the `lstm` extra (`torch`); without it, training still succeeds and
  reports that the LSTM path is unavailable.
- The financial report body is always deterministic. The optional LLM brief is disabled unless
  `LLM_PROVIDER` and `LLM_API_KEY` are set (`groq`, `gemini`, `openrouter`, `openai`, or
  `anthropic`); failures degrade to a friendly status message without blocking the deterministic
  report.

See [docs/roadmap.md](docs/roadmap.md) for future phases. Forecasting is experimental; agent
capabilities remain future work.

## Disclaimer

This project is for educational and research use only. It does not provide investment advice, trading recommendations, or guarantees of data completeness.

## Contributors

- Prince Raval
- Deep Trivedi
