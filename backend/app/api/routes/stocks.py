from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_clerk_user
from app.db.session import get_db
from app.repositories.stock_repository import StockRepository
from app.schemas.stock import (
    BatchSyncItem,
    BatchSyncRequest,
    BatchSyncResponse,
    StockLatestResponse,
    StockListResponse,
    StockSyncResponse,
)
from app.services.stock_service import StockService

router = APIRouter(prefix="/stocks", tags=["stocks"])

CONTEXT_SYMBOLS = ("SPY", "QQQ", "VIX")


def service(request: Request, db: AsyncSession) -> StockService:
    return StockService(
        StockRepository(db), request.app.state.alpha_vantage, request.app.state.cache
    )


@router.post(
    "/sync-batch",
    response_model=BatchSyncResponse,
    status_code=status.HTTP_200_OK,
    summary="Synchronize multiple symbols",
)
async def sync_batch(
    payload: BatchSyncRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> BatchSyncResponse:
    results: list[BatchSyncItem] = []
    for symbol in payload.symbols:
        try:
            sync = await service(request, db).sync(symbol)
            results.append(
                BatchSyncItem(
                    symbol=sync.symbol,
                    ok=True,
                    inserted_or_updated_records=sync.inserted_or_updated_records,
                    detail="synced",
                )
            )
        except Exception as exc:
            results.append(
                BatchSyncItem(symbol=symbol.upper(), ok=False, detail=str(exc))
            )
    return BatchSyncResponse(count=len(results), data=results)


@router.post(
    "/sync-context",
    response_model=BatchSyncResponse,
    summary="Synchronize SPY/QQQ/VIX context symbols",
)
async def sync_context(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> BatchSyncResponse:
    return await sync_batch(
        BatchSyncRequest(symbols=list(CONTEXT_SYMBOLS)), request, db, _
    )


@router.post(
    "/{symbol}/sync",
    response_model=StockSyncResponse,
    status_code=status.HTTP_200_OK,
    summary="Synchronize daily stock prices",
    description="Fetches Alpha Vantage daily prices and idempotently stores them in SQLite.",
)
async def sync_stock(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> StockSyncResponse:
    return await service(request, db).sync(symbol)


@router.get(
    "/{symbol}",
    response_model=StockListResponse,
    summary="Read stored stock prices",
    description=("Returns filtered SQLite records, using Redis as an optional five-minute cache."),
)
async def get_stock_prices(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    start_date: date | None = None,
    end_date: date | None = None,
    limit: Annotated[int, Query(ge=1, le=5000)] = 100,
    order: Literal["asc", "desc"] = "desc",
) -> StockListResponse:
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=422, detail="start_date must be before or equal to end_date"
        )
    result = await service(request, db).get_prices(symbol, start_date, end_date, limit, order)
    if not result.data:
        raise HTTPException(status_code=404, detail=f"No stored prices found for {result.symbol}")
    return result


@router.get(
    "/{symbol}/latest",
    response_model=StockLatestResponse,
    summary="Read the latest stored price",
    description="Returns the newest stored daily record for a symbol.",
)
async def get_latest_stock_price(
    symbol: str, request: Request, db: Annotated[AsyncSession, Depends(get_db)]
) -> StockLatestResponse:
    result = await service(request, db).get_latest(symbol)
    if result is None:
        raise HTTPException(status_code=404, detail="No stored prices found for this symbol")
    return result
