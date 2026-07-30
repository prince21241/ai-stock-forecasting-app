import type { ExperimentRun, PortfolioSimResponse } from "../types/stock";
import { formatModelName } from "../utils/market";

type Props = {
  portfolio: PortfolioSimResponse | null;
  experiments: ExperimentRun[];
  loading: boolean;
  onSimulate: () => void;
  onRefreshExperiments: () => void;
  onRank: () => void;
};

export function EvaluationPanel({
  portfolio,
  experiments,
  loading,
  onSimulate,
  onRefreshExperiments,
  onRank,
}: Props) {
  return (
    <section className="panel evaluation-panel">
      <div className="panel-heading">
        <h3>Evaluation</h3>
        <div className="panel-actions">
          <button type="button" onClick={onRank} disabled={loading}>
            Rank
          </button>
          <button type="button" onClick={onSimulate} disabled={loading}>
            Portfolio sim
          </button>
          <button type="button" onClick={onRefreshExperiments} disabled={loading}>
            Experiments
          </button>
        </div>
      </div>
      {portfolio ? (
        <div className="evaluation-metrics">
          <p>
            <span>Return</span>
            <strong>{portfolio.final_return_percent.toFixed(2)}%</strong>
          </p>
          <p>
            <span>Sharpe</span>
            <strong>{portfolio.sharpe.toFixed(2)}</strong>
          </p>
          <p>
            <span>Max DD</span>
            <strong>{portfolio.max_drawdown_percent.toFixed(2)}%</strong>
          </p>
          <p>
            <span>Cost drag</span>
            <strong>{portfolio.cost_drag_percent.toFixed(2)}%</strong>
          </p>
          <p className="evaluation-note">
            Symbols: {portfolio.symbols_used.join(", ") || "none"} · trades{" "}
            {portfolio.trade_count}
          </p>
        </div>
      ) : (
        <p className="panel-empty">
          Rank watchlist, then run portfolio simulation with transaction costs.
        </p>
      )}
      {experiments.length > 0 && (
        <table className="lab-table">
          <thead>
            <tr>
              <th>When</th>
              <th>Symbol</th>
              <th>Model</th>
              <th>MAE</th>
              <th>Brier</th>
              <th>Sharpe</th>
              <th>Signal</th>
            </tr>
          </thead>
          <tbody>
            {experiments.slice(0, 12).map((run) => (
              <tr key={run.id}>
                <td>{new Date(run.created_at).toLocaleDateString()}</td>
                <td>{run.symbol}</td>
                <td>{formatModelName(run.model_name)}</td>
                <td>{run.model_mae_percent.toFixed(2)}</td>
                <td>{run.brier_score == null ? "—" : run.brier_score.toFixed(3)}</td>
                <td>
                  {run.strategy_sharpe == null ? "—" : run.strategy_sharpe.toFixed(2)}
                </td>
                <td>{run.signal_status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
