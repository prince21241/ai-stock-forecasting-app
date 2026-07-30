from datetime import date, timedelta
from decimal import Decimal

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.stock_repository import StockRepository
from app.schemas.stock import StockPriceCreate


async def seed_prices(session: AsyncSession, count: int = 100) -> None:
    start = date(2023, 1, 2)
    prices = []
    close = Decimal("100")
    for index in range(count):
        close *= Decimal("1.001") + Decimal(index % 7 - 3) / Decimal("1000")
        prices.append(
            StockPriceCreate(
                symbol="AAPL",
                trading_date=start + timedelta(days=index),
                open_price=close * Decimal("0.998"),
                high_price=close * Decimal("1.008"),
                low_price=close * Decimal("0.992"),
                close_price=close,
                volume=1_000_000 + index * 1000,
            )
        )
    await StockRepository(session).bulk_upsert_prices(prices)


async def test_train_forecast_returns_evaluation(
    client: AsyncClient, session: AsyncSession
) -> None:
    await seed_prices(session)
    response = await client.post("/api/v1/forecasts/AAPL/train")
    assert response.status_code == 200
    body = response.json()
    assert body["symbol"] == "AAPL"
    assert body["training_observations"] == 79
    assert body["metrics"]["validation_observations"] == 19
    assert 0 <= body["probability_up_percent"] <= 100
    assert body["price_range_low"] < body["price_range_high"]
    assert body["id"] is not None
    assert body["signal_status"] in {"qualified", "no_signal"}
    assert body["sentiment_features_used"] in {True, False}
    assert len(body["model_comparison"]) >= 2
    assert body["sentiment_comparison"]["available"] is True
    assert body["sentiment_comparison"]["price_only_mae_percent"] is not None
    assert body["calibration"] is not None
    assert 0 <= body["calibration"]["brier_score"] <= 1
    assert len(body["horizons"]) == 7
    assert {horizon["horizon"] for horizon in body["horizons"]} == {
        "1d",
        "5d",
        "20d",
        "volatility",
        "risk_adjusted",
        "threshold_hit",
        "max_drawdown_5d",
    }
    assert "regime_calibration" in body
    assert body["context_features_used"] in {True, False}
    assert isinstance(body["regime_calibration"], list)
    assert isinstance(body.get("path_7d"), list)
    assert "transfer_learning" in body
    assert body["regime"] is not None
    assert body["regime"]["regime"] in {
        "insufficient_data",
        "high_volatility",
        "low_volatility",
        "normal",
    }
    assert "gates_forecast" in body["regime"]
    assert body["backtest"] is not None
    assert body["backtest"]["trade_count"] >= 0
    assert len(body["backtest"]["equity_curve"]) == body["metrics"]["validation_observations"]
    assert isinstance(body["feature_importance"], list)
    assert len(body["feature_importance"]) >= 1
    assert body["conformal"] is not None
    assert body["volatility_model"] is not None
    assert body["drift"] is not None
    if body["regime"]["gates_forecast"]:
        assert body["signal_status"] == "no_signal"
        assert body["backtest"]["trade_count"] == 0
    assert any(
        entry["model_name"] in {
            "persistence_v1",
            "historical_mean_v1",
            "seasonal_naive_5d_v1",
            "ensemble_ridge_lgbm_v1",
            "regime_conditional_ridge_v1",
        }
        for entry in body["model_comparison"]
    )
    selected = [entry for entry in body["model_comparison"] if entry["selected"]]
    assert len(selected) == 1
    assert selected[0]["model_name"] == body["model_name"]

    latest = await client.get("/api/v1/forecasts/AAPL/latest")
    assert latest.status_code == 200
    assert latest.json()["id"] == body["id"]
    assert len(latest.json()["horizons"]) == 7
    assert latest.json()["regime"]["regime"] == body["regime"]["regime"]
    assert latest.json()["backtest"]["trade_count"] == body["backtest"]["trade_count"]

    experiments = await client.get("/api/v1/forecasts/experiments?limit=10")
    assert experiments.status_code == 200
    assert experiments.json()["count"] >= 1
    assert experiments.json()["data"][0]["symbol"] == "AAPL"

    await client.post("/api/v1/forecasts/AAPL/train")
    history = await client.get("/api/v1/forecasts/AAPL/history?limit=5")
    assert history.status_code == 200
    assert history.json()["count"] == 2
    assert len(history.json()["data"]) == 2


async def test_train_forecast_requires_history(client: AsyncClient) -> None:
    response = await client.post("/api/v1/forecasts/MSFT/train")
    assert response.status_code == 422
    assert "At least 100" in response.json()["detail"]


async def test_latest_forecast_returns_404_when_missing(client: AsyncClient) -> None:
    response = await client.get("/api/v1/forecasts/MSFT/latest")
    assert response.status_code == 404


async def test_portfolio_simulation_endpoint(
    client: AsyncClient, session: AsyncSession
) -> None:
    await seed_prices(session, count=100)
    response = await client.post(
        "/api/v1/forecasts/portfolio",
        json={"symbols": ["AAPL"], "transaction_cost_bps": 5.0},
    )
    assert response.status_code == 200
    body = response.json()
    assert "AAPL" in body["symbols_used"]
    assert body["trade_count"] >= 0
    assert isinstance(body["equity_curve"], list)
