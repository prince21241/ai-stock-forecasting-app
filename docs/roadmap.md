# Roadmap

## Phase 1 — data foundation (complete)

- Alpha Vantage daily ingestion
- SQLite normalized storage and Alembic migrations
- Redis read caching with graceful fallback
- FastAPI endpoints and React dashboard
- Docker Compose, tests, linting, and documentation

## Phase 2 — experimental forecasting (complete)

- User-triggered next-trading-day forecast with automatic model selection
- Ridge regression and LightGBM compared via the same walk-forward evaluation
- OHLCV-derived momentum, volatility, moving-average, range, and volume features
- Optional Alpha Vantage news sentiment features (1d/3d/7d relevance-weighted scores and 7-day article volume)
- Sentiment A/B comparison: price-only versus with-sentiment walk-forward MAE on the dashboard
- Platt-scaled calibrated up-probabilities with Brier score and reliability bins
- Multi-horizon forecasts for 1-day, 5-day, 20-day returns and next-day volatility, each with its own quality gate
- Expanding-window walk-forward evaluation against a zero-return baseline
- Empirical prediction range, direction estimate, dashboard model comparison, and disclosure
- Persisted forecast-run history with model versions, comparison metrics, and evaluation metrics
- Quality gate that separates qualified experiments from `no_signal` results
- Volatility regime detection that gates high-volatility forecasts to `no_signal`
- Walk-forward long/flat strategy backtest versus buy-and-hold (Sharpe, drawdown, hit rate, equity curve)
- Latest ticker-specific news and provider sentiment with graceful failure and Redis caching

The model requires at least 100 stored daily records. Prefer full-history sync so walk-forward
windows are longer than Alpha Vantage's compact feed. It is an educational experiment, is not
automatically retrained, and does not provide investment advice or guaranteed probabilities.

## Phase 3 — advanced experimental ML (complete)

- Feature importance / explainability for the selected model
- Walk-forward conformal prediction intervals for price ranges
- Additional baselines: persistence, historical mean, seasonal naive (5d)
- Ensemble blend of ridge + LightGBM
- Regime-conditional ridge models by volatility regime
- EWMA / GARCH-proxy volatility model for risk sizing and the volatility horizon
- Drift detection versus the previous forecast run (can force `no_signal`)
- Cross-sectional watchlist ranking (`POST /forecasts/rank`)
- Batch retrain endpoint for scheduled/nightly jobs (`POST /forecasts/retrain`)
- Full daily history sync (`ALPHA_VANTAGE_OUTPUTSIZE=full`) for longer walk-forward windows
- Context features: sector ETF relative strength (SPY/QQQ), VIX, treasury 10Y, earnings proximity; options IV slot reserved/zero when unavailable
- Additional targets/horizons: risk-adjusted return, 5-day threshold hit, next-5d max drawdown
- Calibration reliability curves split by volatility regime
- Walk-forward watchlist portfolio simulation with transaction costs (`POST /forecasts/portfolio`)
- Experiment tracking table for params / MAE / Brier / Sharpe (`GET /forecasts/experiments`)

## Phase 4 — path, reports, LSTM option, auth hardening (complete)

- 7-day open/close path forecast persisted with each train and drawn on the chart
- Deterministic financial research report (`GET /forecasts/{symbol}/report`) from forecast + news
- Optional PyTorch LSTM with measured fine-tune vs scratch timing (`pip install -e ".[lstm]"`)
- Richer experiment comparison UI (date/model/MAE/Brier/Sharpe/signal)
- One-click SPY/QQQ/VIX context sync (`POST /stocks/sync-context`)
- Full-history chart range (`ALL`) and longer price loads (up to 5000 bars)
- Watchlist ops loop: rank → portfolio sim → experiments
- Optional Clerk JWT verification when `CLERK_JWKS_URL` is set
- Docker Compose deploy path with Clerk/API build args

## Phase 5 — polish and optional LLM brief (complete)

- Fix watchlist ranking crash for unavailable symbols (`rank` assigned after sort)
- Ranking UX: unavailable rows muted with reason tooltip
- Optional LLM research brief on top of the deterministic financial report
  (`LLM_PROVIDER=openai|anthropic` + `LLM_API_KEY`; graceful disable/fail)

## Phase 6 — free LLM providers (complete)

- Expand `LLM_PROVIDER` to `groq | gemini | openrouter | openai | anthropic`
- OpenAI-compatible clients for Groq and OpenRouter; Gemini `generateContent`
- Friendly dashboard errors for 429 / missing credits (suggest Groq or Gemini)

## Phase 7 — grounded LLM research features (complete)

- Watchlist rank explainer (one paragraph from rank/score/signal/reason only)
- Report risk notes rewrite from forecast metrics + educational disclaimer
- News digest (3 bullets from fetched headlines tied to forecast snapshot)
- Ask-the-report Q&A (`POST /forecasts/{symbol}/ask-report`) scoped to report + forecast
- AI news summary in the ticker News panel (`GET /news/{symbol}`) grounded in fetched headlines

## Future phases (not implemented)

- Feature-store / MLflow-equivalent cloud tracking
- Multi-agent orchestration (LangGraph/Bedrock) and approval workflows
- Production observability and managed cloud infrastructure (EKS/Terraform)

Future work must be designed and validated separately. The application must not represent these capabilities as available until they are implemented and tested.
