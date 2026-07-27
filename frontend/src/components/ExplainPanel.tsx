import type { ForecastResponse } from "../types/stock";

export function ExplainPanel({ forecast }: { forecast: ForecastResponse | null }) {
  const importance = forecast?.feature_importance?.slice(0, 6) ?? [];
  const conformal = forecast?.conformal;
  const vol = forecast?.volatility_model;

  return (
    <section className="panel explain-panel">
      <div className="panel-heading">
        <h3>Why this signal</h3>
      </div>
      {!forecast ? (
        <p className="panel-empty">Train a forecast to see feature importance and conformal ranges.</p>
      ) : (
        <>
          <div className="importance-list">
            {importance.map((item) => (
              <div key={item.name}>
                <span>{item.name.replaceAll("_", " ")}</span>
                <div className="importance-track">
                  <div style={{ width: `${Math.max(item.importance * 100, 4)}%` }} />
                </div>
                <em>{(item.importance * 100).toFixed(0)}%</em>
              </div>
            ))}
          </div>
          <div className="explain-meta">
            {conformal && (
              <p>
                Conformal {Math.round(conformal.confidence_level * 100)}% return band:
                {" "}
                {conformal.predicted_return_low_percent.toFixed(2)}% to {conformal.predicted_return_high_percent.toFixed(2)}%
              </p>
            )}
            {vol && (
              <p>
                Vol model {vol.forecast_volatility_percent.toFixed(2)}% · risk scalar {vol.risk_scalar.toFixed(2)}
              </p>
            )}
          </div>
        </>
      )}
    </section>
  );
}
