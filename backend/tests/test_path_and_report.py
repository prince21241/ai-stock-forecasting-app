from datetime import UTC, date, datetime

import numpy as np

from app.schemas.forecast import (
    ForecastMetrics,
    ForecastResponse,
    PathDayForecast,
    TransferLearningSummary,
)
from app.services.path_service import forecast_seven_day_path
from app.services.report_service import (
    build_financial_report_markdown,
    markdown_to_simple_html,
)


def test_seven_day_path_returns_points() -> None:
    close = np.cumsum(np.ones(120)) + 100
    open_ = close * 0.999
    volume = np.full(120, 1_000_000.0)
    result = forecast_seven_day_path(close, open_, volume)
    assert result.method == "ridge_multioutput_7d"
    assert len(result.points) == 7
    assert result.points[0].predicted_close > 0


def test_report_markdown_includes_snapshot() -> None:
    forecast = ForecastResponse(
        symbol="AAPL",
        as_of_date=date(2024, 1, 2),
        latest_close=100.0,
        predicted_return_percent=0.5,
        predicted_price=100.5,
        price_range_low=99.0,
        price_range_high=102.0,
        probability_up_percent=55.0,
        training_observations=80,
        model_name="ridge_regression_v1",
        model_version="AAPL-test",
        trained_at=datetime.now(UTC),
        signal_status="no_signal",
        path_7d=[
            PathDayForecast(
                day=1,
                predicted_open=100.1,
                predicted_close=100.4,
                predicted_open_return_percent=0.1,
                predicted_close_return_percent=0.4,
            )
        ],
        transfer_learning=TransferLearningSummary(
            available=False,
            message="Install optional backend extra `lstm`.",
        ),
        metrics=ForecastMetrics(
            model_mae_percent=1.0,
            baseline_mae_percent=1.2,
            directional_accuracy_percent=55.0,
            validation_observations=20,
            beats_baseline=True,
        ),
    )
    markdown = build_financial_report_markdown(forecast)
    assert "Financial research report" in markdown
    assert "7-day open/close path" in markdown
    html = markdown_to_simple_html(markdown)
    assert "<h1>" in html
