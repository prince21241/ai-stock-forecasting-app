import type { NewsArticle } from "../types/stock";

function relativeTime(iso: string): string {
  const seconds = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 1000));
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${hours}h ago`;
  return new Date(iso).toLocaleDateString();
}

export function StockNews({
  symbol,
  articles,
  loading,
  error,
  llmSummary,
  llmStatus,
  llmMessage,
  llmMeta,
}: {
  symbol: string;
  articles: NewsArticle[];
  loading: boolean;
  error: string;
  cached?: boolean;
  llmSummary?: string | null;
  llmStatus?: string;
  llmMessage?: string;
  llmMeta?: string;
}) {
  const status = llmStatus ?? "disabled";

  return (
    <section className="panel news-panel" id="news">
      <div className="panel-heading">
        <h3>{symbol} News</h3>
        <a href="#news">View all</a>
      </div>
      {loading && <p className="panel-empty">Loading headlines…</p>}
      {!loading && error && <p className="panel-empty">{error}</p>}
      {!loading && !error && articles.length === 0 && (
        <p className="panel-empty">Load a stock to see its latest news.</p>
      )}
      {!loading && articles.length > 0 && (
        <>
          <div className={`report-llm report-llm-${status} news-ai-summary`}>
            <div className="report-llm-heading">
              <h4>AI news summary</h4>
              <span>{status === "available" ? llmMeta || "llm" : status}</span>
            </div>
            {status === "available" && llmSummary ? (
              <p className="report-llm-body">{llmSummary}</p>
            ) : (
              <p className="report-llm-body muted">
                {llmMessage ||
                  "Configure LLM_PROVIDER to summarize these headlines with AI."}
              </p>
            )}
          </div>
          <ul className="news-list">
            {articles.slice(0, 6).map((article) => (
              <li key={article.url}>
                <a href={article.url} target="_blank" rel="noreferrer">
                  {article.title}
                </a>
                <span>
                  {article.source} · {relativeTime(article.published_at)}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
      {articles.length > 0 && (
        <a className="news-footer-link" href="#news">
          View all news
        </a>
      )}
    </section>
  );
}
