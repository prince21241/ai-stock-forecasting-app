from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest

from app.core.exceptions import AlphaVantageRateLimitError
from app.schemas.forecast import RankedSymbol
from app.services.forecast_service import ForecastService, InsufficientForecastDataError
from app.services.llm_brief_service import (
    LlmTextResult,
    answer_report_question,
    digest_news,
    explain_ranking,
    format_llm_failure,
    generate_research_brief,
    resolve_llm_config,
)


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
async def test_rank_symbols_handles_unavailable_without_crash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service = ForecastService(
        stock_repository=AsyncMock(),
        forecast_repository=AsyncMock(),
    )
    service.get_latest = AsyncMock(return_value=None)  # type: ignore[method-assign]
    service.train_and_forecast = AsyncMock(  # type: ignore[method-assign]
        side_effect=InsufficientForecastDataError("Need more bars")
    )
    monkeypatch.setattr(
        "app.services.forecast_service.explain_ranking",
        AsyncMock(
            return_value=LlmTextResult(
                status="disabled",
                message="LLM disabled",
            )
        ),
    )

    response = await service.rank_symbols(["AAPL", "MSFT"], retrain=False)
    assert response.count == 2
    assert [row.rank for row in response.data] == [1, 2]
    assert all(row.signal_status == "unavailable" for row in response.data)
    assert all(row.score == -999.0 for row in response.data)
    assert response.llm_status == "disabled"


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


def test_resolve_llm_config_groq_default_model() -> None:
    settings = SimpleNamespace(llm_provider="groq", llm_api_key="gsk-test", llm_model="")
    provider, _, model = resolve_llm_config(settings)
    assert provider == "groq"
    assert "llama" in model


def test_format_llm_failure_openai_429() -> None:
    request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    response = httpx.Response(429, request=request, text="Too Many Requests")
    message = format_llm_failure(
        httpx.HTTPStatusError("rate limited", request=request, response=response),
        provider="openai",
    )
    assert "groq" in message.lower()
    assert "credit" in message.lower() or "quota" in message.lower()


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
    assert "groq" in result.message.lower()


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


@pytest.mark.asyncio
async def test_generate_research_brief_groq_success(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        llm_provider="groq",
        llm_api_key="gsk-test",
        llm_model="",
        llm_timeout_seconds=5.0,
    )
    captured: dict[str, str] = {}

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"choices": [{"message": {"content": "Groq educational brief."}}]}

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers=None, json=None, params=None):
            captured["url"] = url
            return FakeResponse()

    monkeypatch.setattr("app.services.llm_brief_service.httpx.AsyncClient", FakeClient)
    result = await generate_research_brief("# Financial research report", settings)
    assert result.status == "available"
    assert result.provider == "groq"
    assert result.brief == "Groq educational brief."
    assert "api.groq.com" in captured["url"]


@pytest.mark.asyncio
async def test_generate_research_brief_maps_429(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        llm_provider="openai",
        llm_api_key="sk-test",
        llm_model="gpt-4o-mini",
        llm_timeout_seconds=5.0,
    )

    class FakeResponse:
        status_code = 429
        text = "Too Many Requests"

        def raise_for_status(self) -> None:
            request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
            raise httpx.HTTPStatusError(
                "Client error '429 Too Many Requests'",
                request=request,
                response=httpx.Response(429, request=request, text=self.text),
            )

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
    result = await generate_research_brief("# Report", settings)
    assert result.status == "failed"
    assert "groq" in result.message.lower()


@pytest.mark.asyncio
async def test_digest_news_skipped_without_headlines() -> None:
    settings = SimpleNamespace(
        llm_provider="groq",
        llm_api_key="gsk-test",
        llm_model="",
        llm_timeout_seconds=5.0,
    )
    result = await digest_news(
        headlines=[],
        forecast_snapshot={"symbol": "AAPL"},
        settings=settings,
    )
    assert result.status == "skipped"
    assert result.text is None


@pytest.mark.asyncio
async def test_explain_ranking_success(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        llm_provider="groq",
        llm_api_key="gsk-test",
        llm_model="",
        llm_timeout_seconds=5.0,
    )

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                "AAPL ranks first because its score and "
                                "qualified signal beat MSFT."
                            )
                        }
                    }
                ]
            }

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
    result = await explain_ranking(
        [
            {
                "symbol": "AAPL",
                "rank": 1,
                "score": 0.6,
                "signal_status": "qualified",
                "reason": "Qualified setup",
            },
            {
                "symbol": "MSFT",
                "rank": 2,
                "score": -1.0,
                "signal_status": "no_signal",
                "reason": "Not qualified",
            },
        ],
        settings,
    )
    assert result.status == "available"
    assert result.text is not None
    assert "AAPL" in result.text


@pytest.mark.asyncio
async def test_summarize_ticker_news_success(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = SimpleNamespace(
        llm_provider="groq",
        llm_api_key="gsk-test",
        llm_model="",
        llm_timeout_seconds=5.0,
    )

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [
                    {"message": {"content": "- Headline one.\n- Headline two."}}
                ]
            }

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
    from app.services.llm_brief_service import summarize_ticker_news

    result = await summarize_ticker_news(
        symbol="AAPL",
        headlines=[{"title": "Apple rises", "source": "Example", "sentiment_label": "Bullish"}],
        settings=settings,
    )
    assert result.status == "available"
    assert result.text is not None
    assert "Headline" in result.text


@pytest.mark.asyncio
async def test_answer_report_question_marks_refusal(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = SimpleNamespace(
        llm_provider="groq",
        llm_api_key="gsk-test",
        llm_model="llama-3.3-70b-versatile",
        llm_timeout_seconds=5.0,
    )

    class FakeResponse:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "choices": [
                    {
                        "message": {
                            "content": (
                                "I can only discuss the current report and forecast, "
                                "so this cannot be answered from the provided context."
                            )
                        }
                    }
                ]
            }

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
    result = await answer_report_question(
        question="What is Bitcoin doing today?",
        report_markdown="# AAPL report",
        forecast_context={"symbol": "AAPL"},
        settings=settings,
    )
    assert result.status == "available"
    assert result.refused is True
