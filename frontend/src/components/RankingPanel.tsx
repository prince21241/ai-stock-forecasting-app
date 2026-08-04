import type { RankedSymbol } from "../types/stock";
import { formatModelName } from "../utils/market";

export function RankingPanel({
  rows,
  loading,
  onRank,
  onSelect,
}: {
  rows: RankedSymbol[];
  loading: boolean;
  onRank: () => void;
  onSelect: (symbol: string) => void;
}) {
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
      )}
    </section>
  );
}
