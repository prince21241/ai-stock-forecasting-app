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

## Phase 3 — advanced experimental ML (current)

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

The model requires at least 100 stored daily records. Full history sync is preferred so evaluation
windows are longer than compact (~100 bar) feeds. It is an educational experiment and does not
provide investment advice.

## Future phases (not implemented)

- Feature-store decisions and richer options IV ingestion
- Multi-agent orchestration and approval workflows
- Production observability, cloud infrastructure, and deployment

Future work must be designed and validated separately. The application must not represent these capabilities as available until they are implemented and tested.
