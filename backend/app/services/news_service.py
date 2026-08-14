from app.core.config import get_settings
from app.schemas.news import StockNewsResponse
from app.services.alpha_vantage_news import AlphaVantageNewsClient
from app.services.cache_service import CacheService
from app.services.llm_brief_service import summarize_ticker_news
from app.utils.validation import normalize_symbol


class NewsService:
    def __init__(self, client: AlphaVantageNewsClient, cache: CacheService) -> None:
        self.client = client
        self.cache = cache

    async def get_latest(self, raw_symbol: str, limit: int) -> StockNewsResponse:
        symbol = normalize_symbol(raw_symbol)
        key = self.cache.stock_key(symbol, "news", {"limit": limit, "llm": "v1"})
        cached = await self.cache.get_json(key)
        if cached:
            cached["cached"] = True
            return StockNewsResponse.model_validate(cached)

        articles = await self.client.fetch(symbol, limit)
        headlines = [
            {
                "title": article.title,
                "source": article.source,
                "published_at": article.published_at.isoformat(),
                "sentiment_label": article.sentiment_label,
            }
            for article in articles[:8]
        ]
        llm = await summarize_ticker_news(
            symbol=symbol,
            headlines=headlines,
            settings=get_settings(),
        )
        result = StockNewsResponse(
            symbol=symbol,
            count=len(articles),
            cached=False,
            data=articles,
            llm_summary=llm.text,
            llm_status=llm.status,
            llm_provider=llm.provider,
            llm_model=llm.model,
            llm_message=llm.message,
        )
        await self.cache.set_json(key, result.model_dump(mode="json"))
        return result
