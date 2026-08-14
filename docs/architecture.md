# Architecture (current)

## System diagram

```mermaid
flowchart TB
  subgraph config["Config (local, gitignored)"]
    ENV[".env<br/>ALPHA_VANTAGE_API_KEY<br/>DATABASE_URL · REDIS_URL<br/>CLERK_JWKS_URL (optional)"]
    FEENV["frontend/.env<br/>VITE_API_BASE_URL · VITE_CLERK_PUBLISHABLE_KEY"]
  end

  subgraph browser["Browser :5173"]
    Welcome["WelcomePage<br/>frontend/src/pages/WelcomePage.tsx"]
    Dashboard["React Dashboard<br/>frontend/src/pages/Dashboard.tsx"]
    APIClient["API client<br/>frontend/src/api/stocks.ts"]
    Welcome --> Dashboard
    Dashboard --> APIClient
  end

  subgraph backend["FastAPI :8000 /api/v1"]
    Routes["Routes<br/>stocks · forecasts · news · health"]
    StockSvc["StockService<br/>backend/app/services/stock_service.py"]
    ForecastSvc["ForecastService<br/>+ path · report · optional LSTM"]
    NewsSvc["NewsService<br/>backend/app/services/news_service.py"]
    AVClient["AlphaVantageClient<br/>backend/app/services/alpha_vantage.py"]
    AVNews["AlphaVantageNewsClient<br/>backend/app/services/alpha_vantage_news.py"]
    Repo["StockRepository<br/>backend/app/repositories/stock_repository.py"]
    Auth["Optional Clerk JWT<br/>app/api/deps.py"]
    Cache["CacheService<br/>optional 5-min Redis cache"]

    Routes --> StockSvc
    Routes --> ForecastSvc
    Routes --> NewsSvc
    Routes --> Auth
    StockSvc --> AVClient
    StockSvc --> Repo
    StockSvc --> Cache
    ForecastSvc --> Repo
    NewsSvc --> AVNews
    NewsSvc --> Cache
  end

  subgraph external["External services"]
    AV["Alpha Vantage API<br/>TIME_SERIES_DAILY · NEWS_SENTIMENT"]
  end

  subgraph storage["Storage"]
    SQLite[("SQLite<br/>stock_agent_ops.db<br/>prices · forecast_runs")]
    Redis[("Redis :6379<br/>optional read cache")]
  end

  FEENV -.-> APIClient
  ENV -.-> backend
  APIClient -->|"Sync / Load / Train / News"| Routes
  AVClient -->|"apikey from .env"| AV
  AVNews --> AV
  Repo --> SQLite
  Cache --> Redis
```

**Security note:** The Alpha Vantage key lives in backend `.env` only. The frontend never calls Alpha Vantage directly.

## Local run (no Docker)

```text
Terminal 1: uvicorn app.main:app --app-dir backend --reload --port 8000
Terminal 2: npm run dev  (from frontend/)
Open:       http://localhost:5173
```

SQLite is built into Python. Redis is optional — reads fall back to SQLite when Redis is unavailable.

## Docker run (optional)

```text
docker compose up --build
  redis + backend (SQLite volume) + frontend
```

The API also calls Alpha Vantage `NEWS_SENTIMENT` for ticker-specific headlines. Normalized news
responses use the existing optional Redis cache and are not stored in SQLite.

The API is separated into routes, services, repositories, schemas, and infrastructure adapters. Routes validate HTTP-specific inputs and delegate. `StockService` coordinates symbol validation, ingestion, persistence, cache invalidation, and reads. `StockRepository` owns SQLAlchemy queries and conflict-safe SQLite upserts. `CacheService` treats Redis as an optional optimization, so SQLite reads still work when Redis is unavailable.

The unique constraint on `(symbol, trading_date, source)` is the final idempotency boundary. Alpha Vantage values are converted to `Decimal`, `date`, and `int` before reaching persistence.

## Request flow

1. The user explicitly selects **Synchronize Data**.
2. FastAPI validates and normalizes the symbol.
3. The Alpha Vantage client fetches and parses daily values.
4. SQLite inserts or updates each unique price identity.
5. Cached reads for that symbol are invalidated.
6. The dashboard requests stored records and renders the result.

Phase 1 remains the data foundation. Phase 2 adds a separate, user-triggered forecast service that
reads stored prices through `StockRepository`, engineers features in memory, performs walk-forward
evaluation, and returns an experimental next-day forecast. It does not add AI agents or cloud
deployment.

Forecast results are stored in `forecast_runs`, including the input cutoff date, model version,
prediction, validation metrics, and quality status. The quality gate requires the model to beat the
zero-return baseline and reach at least 55% directional accuracy; failing runs remain visible as
`no_signal` for auditability rather than being presented as actionable predictions.

Phase 4 persists a 7-day open/close path with each train, serves a deterministic markdown/HTML
research report from the latest forecast plus news, optionally times an LSTM fine-tune versus
scratch path when PyTorch is installed, and can require Clerk Bearer JWTs on mutating routes when
`CLERK_JWKS_URL` is configured.

Phase 5 assigns watchlist ranks after sorting (so unavailable symbols no longer crash validation)
and can optionally call an LLM to write a short research brief that summarizes the
deterministic report only. Phase 6 accepts `LLM_PROVIDER` values
`groq | gemini | openrouter | openai | anthropic`. Without `LLM_PROVIDER` + `LLM_API_KEY`,
report generation still returns the deterministic markdown/HTML with `llm_status=disabled`.
Quota and rate-limit failures return actionable dashboard copy instead of raw HTTP URLs.
Phase 7 adds grounded LLM helpers on top of that path: watchlist rank explanation,
plain-English risk notes, a three-bullet news digest, and ask-the-report Q&A
(`POST /forecasts/{symbol}/ask-report`) that refuses questions outside the current
report and forecast context.
