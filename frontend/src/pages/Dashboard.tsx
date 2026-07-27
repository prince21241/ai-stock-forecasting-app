import { useEffect, useState } from "react";
import {
  loadForecastHistory,
  loadStockData,
  loadStockNews,
  synchronizeStock,
  trainForecast,
} from "../api/stocks";
import { ErrorMessage } from "../components/ErrorMessage";
import { ForecastLab } from "../components/ForecastLab";
import { Header } from "../components/Header";
import { HorizonsPanel } from "../components/HorizonsPanel";
import { LoadingState } from "../components/LoadingState";
import { MetricCards } from "../components/MetricCards";
import { SignalPanel } from "../components/SignalPanel";
import { StatusBar } from "../components/StatusBar";
import { StockChart } from "../components/StockChart";
import { StockNews } from "../components/StockNews";
import { StockToolbar } from "../components/StockToolbar";
import { WatchlistPanel, type WatchlistQuote } from "../components/WatchlistPanel";
import { useWatchlist } from "../hooks/useWatchlist";
import type { ForecastResponse, NewsArticle, StockListResponse } from "../types/stock";
import { dailyChangePercent } from "../utils/market";

export function Dashboard() {
  const [symbol, setSymbol] = useState("AAPL");
  const [result, setResult] = useState<StockListResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [newsLoading, setNewsLoading] = useState(false);
  const [newsError, setNewsError] = useState("");
  const [lastSyncAt, setLastSyncAt] = useState<Date | null>(null);
  const [quotes, setQuotes] = useState<Record<string, WatchlistQuote>>({});
  const { favorites, isFavorite, toggleFavorite } = useWatchlist();

  function rememberQuote(data: StockListResponse) {
    const ascending = [...data.data].sort((a, b) => a.trading_date.localeCompare(b.trading_date));
    const latest = ascending.at(-1);
    const previous = ascending.at(-2);
    if (!latest) return;
    const close = Number(latest.close_price);
    setQuotes((current) => ({
      ...current,
      [data.symbol]: {
        symbol: data.symbol,
        close,
        changePercent: dailyChangePercent(close, previous ? Number(previous.close_price) : null),
      },
    }));
  }

  async function loadData(target = symbol) {
    const data = await loadStockData(target.trim());
    setResult(data);
    rememberQuote(data);
    try {
      const history = await loadForecastHistory(data.symbol);
      setForecast(history.data[0] ?? null);
    } catch {
      setForecast(null);
    }
    return data;
  }

  async function refreshNews(target: string) {
    setNewsLoading(true);
    setNewsError("");
    try {
      const response = await loadStockNews(target);
      setNews(response.data);
    } catch (caught) {
      setNews([]);
      setNewsError(caught instanceof Error ? caught.message : "Unable to load news.");
    } finally {
      setNewsLoading(false);
    }
  }

  async function selectSymbol(next: string) {
    setSymbol(next);
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const data = await loadData(next);
      await refreshNews(data.symbol);
      setSuccess(`${data.count} stored ${data.symbol} records loaded${data.cached ? " from cache" : ""}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load symbol.");
    } finally {
      setLoading(false);
    }
  }

  async function run(action: "sync" | "load") {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const target = symbol.trim();
      if (action === "sync") {
        const sync = await synchronizeStock(target);
        setLastSyncAt(new Date());
        await loadData(sync.symbol);
        await refreshNews(sync.symbol);
        setSuccess(`${sync.symbol} synchronized: ${sync.inserted_or_updated_records} records stored or updated.`);
      } else {
        const data = await loadData(target);
        await refreshNews(data.symbol);
        setSuccess(`${data.count} stored ${data.symbol} records loaded${data.cached ? " from cache" : ""}.`);
      }
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "An unexpected error occurred.");
    } finally {
      setLoading(false);
    }
  }

  async function runForecast() {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const data = await trainForecast(symbol.trim());
      setForecast(data);
      setSuccess(`${data.symbol} forecast trained and walk-forward evaluated.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to train forecast.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let cancelled = false;
    async function warmFavorites() {
      for (const item of favorites) {
        if (cancelled || quotes[item]) continue;
        try {
          const data = await loadStockData(item);
          if (!cancelled) rememberQuote(data);
        } catch {
          // Keep the watchlist usable even if a symbol has no stored rows yet.
        }
      }
    }
    void warmFavorites();
    return () => {
      cancelled = true;
    };
  }, [favorites]);

  const activeSymbol = result?.symbol ?? symbol.toUpperCase();

  return (
    <div className="ops-shell">
      <Header />
      <StatusBar lastSyncAt={lastSyncAt} />
      <main className="ops-main">
        <StockToolbar
          symbol={symbol}
          favorites={favorites}
          favorite={isFavorite(symbol)}
          onToggleFavorite={() => void toggleFavorite(symbol)}
          disabled={loading}
          onSearch={(next) => void selectSymbol(next)}
          onSync={() => void run("sync")}
          onLoad={() => void run("load")}
          onTrain={() => void runForecast()}
        />

        {loading && <LoadingState />}
        {error && <ErrorMessage message={error} />}
        {success && <div className="message success" role="status">{success}</div>}

        <MetricCards result={result} forecast={forecast} />

        <div className="ops-grid">
          <StockChart rows={result?.data ?? []} symbol={activeSymbol} forecast={forecast} />
          <aside className="ops-sidebar">
            <WatchlistPanel
              favorites={favorites}
              quotes={quotes}
              activeSymbol={activeSymbol}
              onSelect={(next) => void selectSymbol(next)}
            />
            <SignalPanel forecast={forecast} />
            <HorizonsPanel forecast={forecast} />
          </aside>
        </div>

        <div className="ops-bottom">
          <ForecastLab forecast={forecast} />
          <StockNews
            symbol={activeSymbol}
            articles={news}
            loading={newsLoading}
            error={newsError}
          />
        </div>
      </main>
      <footer className="ops-footer">
        <p>For educational and research use only. This application does not provide financial advice.</p>
        <span>Stock Agent Ops · Phase 2 complete</span>
      </footer>
    </div>
  );
}
