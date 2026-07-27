import type { ForecastResponse } from "../types/stock";
import { formatModelName } from "../utils/market";

export function ForecastLab({ forecast }: { forecast: ForecastResponse | null }) {
  const comparison = forecast?.model_comparison ?? [];
  const maxMae = Math.max(...comparison.map((entry) => entry.model_mae_percent), 0.01);

  return (
    <section className="panel forecast-lab" id="forecasts">
      <div className="panel-heading">
        <h3>Forecast Lab</h3>
      </div>
      {!comparison.length ? (
        <p className="panel-empty">Train a forecast to compare models by walk-forward MAE.</p>
      ) : (
        <div className="forecast-lab-grid">
          <div>
            <p className="lab-caption">Model Comparison (MAE)</p>
            <div className="mae-bars" role="img" aria-label="Model MAE comparison">
              {comparison.map((entry) => (
                <div key={`${entry.model_name}-${entry.feature_set}`} className={entry.selected ? "selected" : undefined}>
                  <span>{formatModelName(entry.model_name)}</span>
                  <div className="mae-track">
                    <div style={{ width: `${Math.max((entry.model_mae_percent / maxMae) * 100, 8)}%` }} />
                  </div>
                  <em>{entry.model_mae_percent.toFixed(2)}</em>
                </div>
              ))}
            </div>
          </div>
          <table className="lab-table">
            <thead>
              <tr>
                <th>Model</th>
                <th>MAE</th>
                <th>Dir %</th>
              </tr>
            </thead>
            <tbody>
              {comparison.map((entry) => (
                <tr key={`${entry.model_name}-${entry.feature_set}-row`} className={entry.selected ? "selected" : undefined}>
                  <td>{formatModelName(entry.model_name)}</td>
                  <td>{entry.model_mae_percent.toFixed(2)}</td>
                  <td>{entry.directional_accuracy_percent.toFixed(1)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {forecast?.regime && (
        <p className="lab-footnote">
          Regime: {forecast.regime.label}
          {forecast.regime.gates_forecast ? " · gated" : ""}
          {forecast.context_features_used ? " · context features on" : ""}
          {forecast.backtest
            ? ` · backtest trades ${forecast.backtest.trade_count}`
            : ""}
          {forecast.regime_calibration?.length
            ? ` · regime calibration slices ${forecast.regime_calibration.length}`
            : ""}
        </p>
      )}
    </section>
  );
}
