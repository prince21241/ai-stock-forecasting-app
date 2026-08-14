from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import require_clerk_user
from app.db.session import get_db
from app.repositories.experiment_repository import ExperimentRepository
from app.repositories.forecast_repository import ForecastRepository
from app.repositories.stock_repository import StockRepository
from app.schemas.forecast import (
    AskReportRequest,
    AskReportResponse,
    ExperimentListResponse,
    FinancialReportResponse,
    ForecastHistoryResponse,
    ForecastResponse,
    PortfolioSimRequest,
    PortfolioSimResponse,
    RankRequest,
    RankResponse,
    RetrainRequest,
    RetrainResponse,
)
from app.services.forecast_service import ForecastService, InsufficientForecastDataError

router = APIRouter(prefix="/forecasts", tags=["forecasts"])


def service(request: Request, db: AsyncSession) -> ForecastService:
    return ForecastService(
        StockRepository(db),
        ForecastRepository(db),
        news_client=request.app.state.news,
        context_client=getattr(request.app.state, "context", None),
        experiment_repository=ExperimentRepository(db),
    )


@router.post("/rank", response_model=RankResponse)
async def rank_forecasts(
    payload: RankRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> RankResponse:
    return await service(request, db).rank_symbols(payload.symbols, retrain=payload.retrain)


@router.post("/retrain", response_model=RetrainResponse)
async def retrain_forecasts(
    payload: RetrainRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> RetrainResponse:
    return await service(request, db).retrain_symbols(payload.symbols)


@router.post("/portfolio", response_model=PortfolioSimResponse)
async def portfolio_simulation(
    payload: PortfolioSimRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> PortfolioSimResponse:
    return await service(request, db).simulate_portfolio(
        payload.symbols,
        transaction_cost_bps=payload.transaction_cost_bps,
        retrain=payload.retrain,
    )


@router.get("/experiments", response_model=ExperimentListResponse)
async def list_experiments(
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    symbol: Annotated[str | None, Query()] = None,
) -> ExperimentListResponse:
    return await service(request, db).list_experiments(limit=limit, symbol=symbol)


@router.post("/{symbol}/train", response_model=ForecastResponse)
async def train_forecast(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[str | None, Depends(require_clerk_user)],
) -> ForecastResponse:
    try:
        return await service(request, db).train_and_forecast(symbol)
    except InsufficientForecastDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{symbol}/report", response_model=FinancialReportResponse)
async def financial_report(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> FinancialReportResponse:
    try:
        return await service(request, db).build_report(symbol)
    except InsufficientForecastDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/{symbol}/ask-report", response_model=AskReportResponse)
async def ask_financial_report(
    symbol: str,
    payload: AskReportRequest,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> AskReportResponse:
    try:
        return await service(request, db).ask_about_report(symbol, payload.question)
    except InsufficientForecastDataError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/{symbol}/latest", response_model=ForecastResponse)
async def latest_forecast(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ForecastResponse:
    result = await service(request, db).get_latest(symbol)
    if result is None:
        raise HTTPException(status_code=404, detail="No stored forecast found for this symbol")
    return result


@router.get("/{symbol}/history", response_model=ForecastHistoryResponse)
async def forecast_history(
    symbol: str,
    request: Request,
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=100)] = 10,
) -> ForecastHistoryResponse:
    data = await service(request, db).get_history(symbol, limit)
    normalized_symbol = data[0].symbol if data else symbol.strip().upper()
    return ForecastHistoryResponse(symbol=normalized_symbol, count=len(data), data=data)
