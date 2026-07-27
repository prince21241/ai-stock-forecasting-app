import type { ExperimentRun, PortfolioSimResponse } from "../types/stock";

type Props = {
  portfolio: PortfolioSimResponse | null;
  experiments: ExperimentRun[];
  loading: boolean;
  onSimulate: () => void;
  onRefreshExperiments: () => void;
};

export function EvaluationPanel({
  portfolio,
  experiments,
  loading,
  onSimulate,
  onRefreshExperiments,
}: Props) {
  return (
    <section className="panel evaluation-panel">
      <div className="panel-heading">
        <h3>Evaluation</h3>
        <div className="panel-actions">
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
          Run a watchlist portfolio simulation with transaction costs.
        </p>
      )}
      {experiments.length > 0 && (
        <table className="lab-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>MAE</th>
              <th>Brier</th>
              <th>Sharpe</th>
            </tr>
          </thead>
          <tbody>
            {experiments.slice(0, 8).map((run) => (
              <tr key={run.id}>
                <td>{run.symbol}</td>
                <td>{run.model_mae_percent.toFixed(2)}</td>
                <td>{run.brier_score == null ? "—" : run.brier_score.toFixed(3)}</td>
                <td>
                  {run.strategy_sharpe == null ? "—" : run.strategy_sharpe.toFixed(2)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
