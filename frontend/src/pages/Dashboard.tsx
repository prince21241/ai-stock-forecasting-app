import { useAuth } from "@clerk/react";
import { useEffect, useState } from "react";
import { setAuthTokenGetter } from "../api/authToken";
import {
  askFinancialReport,
  loadExperiments,
  loadFinancialReport,
  loadForecastHistory,
  loadStockData,
  loadStockNews,
  rankForecasts,
  simulatePortfolio,
  synchronizeContext,
  synchronizeStock,
  trainForecast,
} from "../api/stocks";
import { ErrorMessage } from "../components/ErrorMessage";
import { EvaluationPanel } from "../components/EvaluationPanel";
import { ExplainPanel } from "../components/ExplainPanel";
import { ForecastLab } from "../components/ForecastLab";
import { Header } from "../components/Header";
import { HorizonsPanel } from "../components/HorizonsPanel";
import { LoadingState } from "../components/LoadingState";
import { MetricCards } from "../components/MetricCards";
import { RankingPanel } from "../components/RankingPanel";
import { ReportPanel } from "../components/ReportPanel";
import { SignalPanel } from "../components/SignalPanel";
import { StatusBar } from "../components/StatusBar";
import { StockChart } from "../components/StockChart";
import { StockNews } from "../components/StockNews";
import { StockToolbar } from "../components/StockToolbar";
import { WatchlistPanel, type WatchlistQuote } from "../components/WatchlistPanel";
import { useWatchlist } from "../hooks/useWatchlist";
import type {
  ExperimentRun,
  FinancialReportResponse,
  ForecastResponse,
  NewsArticle,
  PortfolioSimResponse,
  RankedSymbol,
  StockListResponse,
} from "../types/stock";
import { dailyChangePercent } from "../utils/market";

export function Dashboard() {
  const { getToken } = useAuth();
  const [symbol, setSymbol] = useState("AAPL");
  const [result, setResult] = useState<StockListResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [news, setNews] = useState<NewsArticle[]>([]);
  const [newsLoading, setNewsLoading] = useState(false);
  const [newsError, setNewsError] = useState("");
  const [newsSummary, setNewsSummary] = useState<string | null>(null);
  const [newsSummaryStatus, setNewsSummaryStatus] = useState("disabled");
  const [newsSummaryMessage, setNewsSummaryMessage] = useState("");
  const [newsSummaryMeta, setNewsSummaryMeta] = useState("");
  const [lastSyncAt, setLastSyncAt] = useState<Date | null>(null);
  const [quotes, setQuotes] = useState<Record<string, WatchlistQuote>>({});
  const [ranking, setRanking] = useState<RankedSymbol[]>([]);
  const [rankExplanation, setRankExplanation] = useState<string | null>(null);
  const [rankExplanationStatus, setRankExplanationStatus] = useState("disabled");
  const [rankExplanationMessage, setRankExplanationMessage] = useState("");
  const [rankExplanationMeta, setRankExplanationMeta] = useState("");
  const [portfolio, setPortfolio] = useState<PortfolioSimResponse | null>(null);
  const [experiments, setExperiments] = useState<ExperimentRun[]>([]);
  const [report, setReport] = useState<FinancialReportResponse | null>(null);
  const { favorites, isFavorite, toggleFavorite } = useWatchlist();

  useEffect(() => {
    setAuthTokenGetter(() => getToken());
    return () => {
      setAuthTokenGetter(null);
    };
  }, [getToken]);

  useEffect(() => {
    void selectSymbol("AAPL");
    // Warm the dashboard once on entry.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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
      setNewsSummary(response.llm_summary ?? null);
      setNewsSummaryStatus(response.llm_status ?? "disabled");
      setNewsSummaryMessage(response.llm_message ?? "");
      setNewsSummaryMeta(
        response.llm_status === "available"
          ? `${response.llm_provider ?? "llm"} · ${response.llm_model ?? "model"}`
          : "",
      );
    } catch (caught) {
      setNews([]);
      setNewsSummary(null);
      setNewsSummaryStatus("disabled");
      setNewsSummaryMessage("");
      setNewsSummaryMeta("");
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

  async function runSyncContext() {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const response = await synchronizeContext();
      setLastSyncAt(new Date());
      const okCount = response.data.filter((item) => item.ok).length;
      setSuccess(`Context synchronized: ${okCount}/${response.count} symbols ok.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to sync context.");
    } finally {
      setLoading(false);
    }
  }

  async function runReport() {
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const data = await loadFinancialReport(symbol.trim());
      setReport(data);
      setSuccess(`Financial report generated for ${data.symbol}.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to generate report.");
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
      const experimentResponse = await loadExperiments(20);
      setExperiments(experimentResponse.data);
      setSuccess(`${data.symbol} forecast trained and walk-forward evaluated.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to train forecast.");
    } finally {
      setLoading(false);
    }
  }

  async function runRanking() {
    if (!favorites.length) {
      setError("Add favorites to the watchlist before ranking.");
      return;
    }
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const response = await rankForecasts(favorites, false);
      setRanking(response.data);
      setRankExplanation(response.llm_explanation ?? null);
      setRankExplanationStatus(response.llm_status ?? "disabled");
      setRankExplanationMessage(response.llm_message ?? "");
      setRankExplanationMeta(
        response.llm_status === "available"
          ? `${response.llm_provider ?? "llm"} · ${response.llm_model ?? "model"}`
          : "",
      );
      setSuccess(`Ranked ${response.count} watchlist symbols.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to rank watchlist.");
    } finally {
      setLoading(false);
    }
  }

  async function runPortfolio() {
    const symbols = favorites.length ? favorites : [symbol.trim()];
    setLoading(true);
    setError("");
    setSuccess("");
    try {
      const response = await simulatePortfolio(symbols);
      setPortfolio(response);
      setSuccess(
        `Portfolio sim on ${response.symbols_used.length} symbols · Sharpe ${response.sharpe.toFixed(2)}.`,
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to simulate portfolio.");
    } finally {
      setLoading(false);
    }
  }

  async function refreshExperiments() {
    setLoading(true);
    setError("");
    try {
      const response = await loadExperiments(20);
      setExperiments(response.data);
      setSuccess(`Loaded ${response.count} experiment runs.`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to load experiments.");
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
          onSyncContext={() => void runSyncContext()}
          onReport={() => void runReport()}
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
            <ExplainPanel forecast={forecast} />
            <RankingPanel
              rows={ranking}
              loading={loading}
              onRank={() => void runRanking()}
              onSelect={(next) => void selectSymbol(next)}
              explanation={rankExplanation}
              explanationStatus={rankExplanationStatus}
              explanationMessage={rankExplanationMessage}
              explanationMeta={rankExplanationMeta}
            />
          </aside>
        </div>

        <div className="ops-bottom" id="ops">
          <ForecastLab forecast={forecast} />
          <EvaluationPanel
            portfolio={portfolio}
            experiments={experiments}
            loading={loading}
            onSimulate={() => void runPortfolio()}
            onRefreshExperiments={() => void refreshExperiments()}
            onRank={() => void runRanking()}
          />
          <ReportPanel
            report={report}
            loading={loading}
            onGenerate={() => void runReport()}
            onAsk={(question) => askFinancialReport(symbol.trim(), question)}
          />
          <StockNews
            symbol={activeSymbol}
            articles={news}
            loading={newsLoading}
            error={newsError}
            llmSummary={newsSummary}
            llmStatus={newsSummaryStatus}
            llmMessage={newsSummaryMessage}
            llmMeta={newsSummaryMeta}
          />
        </div>
      </main>
      <footer className="ops-footer">
        <p>For educational and research use only. This application does not provide financial advice.</p>
        <span>Stock Agent Ops · Phase 7 research console</span>
      </footer>
    </div>
  );
}
