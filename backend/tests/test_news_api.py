from unittest.mock import AsyncMock

from httpx import AsyncClient

from app.services.alpha_vantage_news import AlphaVantageNewsClient
from app.services.llm_brief_service import LlmTextResult


def test_parse_news_payload() -> None:
    payload = {
        "feed": [
            {
                "title": "Apple update",
                "url": "https://example.test/apple",
                "source": "Example",
                "time_published": "20260718T1200",
                "summary": "Summary",
                "banner_image": "",
                "overall_sentiment_label": "Neutral",
                "overall_sentiment_score": "0.1",
                "ticker_sentiment": [
                    {
                        "ticker": "AAPL",
                        "relevance_score": "0.95",
                        "ticker_sentiment_score": "0.3",
                        "ticker_sentiment_label": "Somewhat-Bullish",
                    }
                ],
            }
        ]
    }
    articles = AlphaVantageNewsClient.parse("AAPL", payload, 10)
    assert len(articles) == 1
    assert articles[0].published_at.isoformat() == "2026-07-18T12:00:00+00:00"
    assert articles[0].relevance_score == 0.95
    assert articles[0].sentiment_label == "Somewhat-Bullish"


async def test_news_endpoint_and_cache(client: AsyncClient, monkeypatch) -> None:
    monkeypatch.setattr(
        "app.services.news_service.summarize_ticker_news",
        AsyncMock(
            return_value=LlmTextResult(
                status="available",
                text="- AAPL headlines lean somewhat bullish.\n- Coverage stays educational only.",
                provider="groq",
                model="llama-3.3-70b-versatile",
                message="AI news summary generated from fetched headlines only.",
            )
        ),
    )
    first = await client.get("/api/v1/news/aapl?limit=10")
    second = await client.get("/api/v1/news/AAPL?limit=10")
    assert first.status_code == 200
    assert first.json()["symbol"] == "AAPL"
    assert first.json()["data"][0]["title"].startswith("AAPL update")
    assert first.json()["cached"] is False
    assert first.json()["llm_status"] == "available"
    assert "bullish" in first.json()["llm_summary"].lower()
    assert second.json()["cached"] is True
    assert second.json()["llm_summary"] == first.json()["llm_summary"]


async def test_news_endpoint_validates_limit(client: AsyncClient) -> None:
    response = await client.get("/api/v1/news/AAPL?limit=100")
    assert response.status_code == 422
