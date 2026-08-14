import type { RankedSymbol } from "../types/stock";
import { formatModelName } from "../utils/market";

export function RankingPanel({
  rows,
  loading,
  onRank,
  onSelect,
  explanation,
  explanationStatus,
  explanationMessage,
  explanationMeta,
}: {
  rows: RankedSymbol[];
  loading: boolean;
  onRank: () => void;
  onSelect: (symbol: string) => void;
  explanation?: string | null;
  explanationStatus?: string;
  explanationMessage?: string;
  explanationMeta?: string;
}) {
  const status = explanationStatus ?? "disabled";

  return (
    <section className="panel ranking-panel">
      <div className="panel-heading">
        <h3>Watchlist ranking</h3>
        <button type="button" className="btn ghost compact" disabled={loading} onClick={onRank}>
          Rank now
        </button>
      </div>
      {rows.length === 0 ? (
        <p className="panel-empty">
          Star symbols, train forecasts, then rank the best qualified setups across your watchlist.
        </p>
      ) : (
        <>
          <table className="lab-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Symbol</th>
                <th>Score</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.symbol}
                  onClick={() => onSelect(row.symbol)}
                  style={{ cursor: "pointer" }}
                  className={row.signal_status === "unavailable" ? "rank-unavailable" : undefined}
                  title={row.reason}
                >
                  <td>{row.rank}</td>
                  <td className="symbol-cell">{row.symbol}</td>
                  <td>{row.score <= -900 ? "—" : row.score.toFixed(2)}</td>
                  <td>
                    {row.signal_status}
                    {row.model_name ? ` · ${formatModelName(row.model_name)}` : ""}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className={`report-llm report-llm-${status} rank-explain`}>
            <div className="report-llm-heading">
              <h4>Rank explainer</h4>
              <span>{status === "available" ? explanationMeta || "llm" : status}</span>
            </div>
            {status === "available" && explanation ? (
              <p className="report-llm-body">{explanation}</p>
            ) : (
              <p className="report-llm-body muted">
                {explanationMessage ||
                  "Configure LLM_PROVIDER to get a one-paragraph ranking explanation."}
              </p>
            )}
          </div>
        </>
      )}
    </section>
  );
}
