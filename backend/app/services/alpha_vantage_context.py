from dataclasses import dataclass
from datetime import date
from decimal import Decimal

import httpx

from app.core.exceptions import (
    AlphaVantageMalformedResponseError,
    AlphaVantageNetworkError,
    AlphaVantageRateLimitError,
    AlphaVantageTimeoutError,
    MissingAPIKeyError,
)
from app.schemas.stock import StockPriceCreate


@dataclass(frozen=True)
class EarningsEvent:
    report_date: date
    fiscal_date_ending: date | None = None


class AlphaVantageContextClient:
    """Optional macro/earnings helpers. Callers should tolerate failures."""

    def __init__(self, api_key: str, base_url: str, timeout: float = 15.0) -> None:
        self.api_key = api_key
        self.base_url = base_url
        self.timeout = timeout

    async def _get(self, params: dict[str, str]) -> dict:
        if not self.api_key or self.api_key == "replace_with_your_key":
            raise MissingAPIKeyError("Alpha Vantage API key is not configured.")
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    self.base_url,
                    params={**params, "apikey": self.api_key},
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise AlphaVantageTimeoutError("Alpha Vantage request timed out.") from exc
        except httpx.HTTPError as exc:
            raise AlphaVantageNetworkError("Alpha Vantage request failed.") from exc
        try:
            payload = response.json()
        except ValueError as exc:
            raise AlphaVantageMalformedResponseError(
                "Alpha Vantage returned invalid JSON."
            ) from exc
        if not isinstance(payload, dict):
            raise AlphaVantageMalformedResponseError("Alpha Vantage response is malformed.")
        if "Note" in payload or "Information" in payload:
            raise AlphaVantageRateLimitError("Alpha Vantage rate limit has been reached.")
        return payload

    async def fetch_treasury_10y(self) -> list[StockPriceCreate]:
        payload = await self._get(
            {
                "function": "TREASURY_YIELD",
                "interval": "daily",
                "maturity": "10year",
            }
        )
        data = payload.get("data")
        if not isinstance(data, list):
            raise AlphaVantageMalformedResponseError("Treasury yield series is missing.")
        records: list[StockPriceCreate] = []
        for item in data:
            if not isinstance(item, dict):
                continue
            raw_value = item.get("value")
            raw_date = item.get("date")
            if raw_value in {None, "."} or not raw_date:
                continue
            value = Decimal(str(raw_value))
            trading_date = date.fromisoformat(str(raw_date))
            records.append(
                StockPriceCreate(
                    symbol="US10Y",
                    trading_date=trading_date,
                    open_price=value,
                    high_price=value,
                    low_price=value,
                    close_price=value,
                    volume=0,
                )
            )
        return sorted(records, key=lambda row: row.trading_date)

    async def fetch_earnings_dates(self, symbol: str) -> list[EarningsEvent]:
        payload = await self._get({"function": "EARNINGS", "symbol": symbol})
        quarterly = payload.get("quarterlyEarnings")
        if not isinstance(quarterly, list):
            return []
        events: list[EarningsEvent] = []
        for item in quarterly:
            if not isinstance(item, dict):
                continue
            report = item.get("reportedDate") or item.get("fiscalDateEnding")
            if not report:
                continue
            fiscal = item.get("fiscalDateEnding")
            events.append(
                EarningsEvent(
                    report_date=date.fromisoformat(str(report)),
                    fiscal_date_ending=date.fromisoformat(str(fiscal)) if fiscal else None,
                )
            )
        return sorted(events, key=lambda event: event.report_date)
