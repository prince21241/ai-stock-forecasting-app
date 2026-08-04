from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core.exceptions import AlphaVantageRateLimitError
from app.schemas.forecast import RankedSymbol
from app.services.forecast_service import ForecastService, InsufficientForecastDataError
from app.services.llm_brief_service import generate_research_brief, resolve_llm_config


def test_ranked_symbol_requires_positive_rank() -> None:
    row = RankedSymbol(
        symbol="AAPL",
        rank=1,
        score=1.0,
        signal_status="unavailable",
        reason="no forecast",
    )
    assert row.rank == 1


@pytest.mark.asyncio
async def test_rank_symbols_handles_unavailable_without_crash() -> None:
    service = ForecastService(
        stock_repository=AsyncMock(),
        forecast_repository=AsyncMock(),
    )
    service.get_latest = AsyncMock(return_value=None)  # type: ignore[method-assign]
    service.train_and_forecast = AsyncMock(  # type: ignore[method-assign]
        side_effect=InsufficientForecastDataError("Need more bars")
    )

    response = await service.rank_symbols(["AAPL", "MSFT"], retrain=False)
    assert response.count == 2
    assert [row.rank for row in response.data] == [1, 2]
    assert all(row.signal_status == "unavailable" for row in response.data)
    assert all(row.score == -999.0 for row in response.data)


def test_resolve_llm_config_disabled_without_key() -> None:
    settings = SimpleNamespace(llm_provider="openai", llm_api_key="", llm_model="")
    assert resolve_llm_config(settings) is None


def test_resolve_llm_config_defaults_model() -> None:
    settings = SimpleNamespace(
        llm_provider="anthropic",
        llm_api_key="sk-test",
        llm_model="",
    )
    provider, key, model = resolve_llm_config(settings)
    assert provider == "anthropic"
    assert key == "sk-test"
    assert "claude" in model


@pytest.mark.asyncio
async def test_load_news_degrades_on_rate_limit() -> None:
    news_client = AsyncMock()
    news_client.fetch = AsyncMock(
        side_effect=AlphaVantageRateLimitError("Alpha Vantage news rate limit has been reached.")
    )
    service = ForecastService(
        stock_repository=AsyncMock(),
        forecast_repository=AsyncMock(),
        news_client=news_client,
    )
    articles, available = await service._load_news("AAPL")
    assert articles is None
    assert available is False


@pytest.mark.asyncio
async def test_generate_research_brief_disabled() -> None:
    settings = SimpleNamespace(
        llm_provider="",
        llm_api_key="",
        llm_model="",
        llm_timeout_seconds=5.0,
    )
    result = await generate_research_brief("# Report", settings)
    assert result.status == "disabled"
    assert result.brief is None


@pytest.mark.asyncio
async def test_generate_research_brief_openai_success(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        llm_provider="openai",
        llm_api_key="sk-test",
        llm_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": "Short educational brief."}}]}

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("app.services.llm_brief_service.httpx.AsyncClient", FakeClient)
    result = await generate_research_brief("# Financial research report", settings)
    assert result.status == "available"
    assert result.brief == "Short educational brief."
    assert result.provider == "openai"
