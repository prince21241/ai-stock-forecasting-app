import type { ForecastResponse } from "../types/stock";
import { formatModelName } from "../utils/market";

export function SignalPanel({ forecast }: { forecast: ForecastResponse | null }) {
  const direction = forecast
    ? forecast.predicted_return_percent >= 0 ? "UP" : "DOWN"
    : "—";
  const feature = forecast?.sentiment_features_used ? "+sentiment" : "price-only";

  return (
    <section className="panel">
      <div className="panel-heading">
        <h3>Signal</h3>
      </div>
      {!forecast ? (
        <p className="panel-empty">Train a forecast to see the live signal.</p>
      ) : (
        <dl className="signal-grid">
          <div>
            <dt>Direction</dt>
            <dd className={direction === "UP" ? "up" : "down"}>{direction}</dd>
          </div>
          <div>
            <dt>P(up)</dt>
            <dd>{forecast.probability_up_percent.toFixed(0)}%</dd>
          </div>
          <div>
            <dt>Model</dt>
            <dd>{formatModelName(forecast.model_name)}</dd>
          </div>
          <div>
            <dt>Top Feature</dt>
            <dd className={forecast.sentiment_features_used ? "up" : undefined}>{feature}</dd>
          </div>
        </dl>
      )}
    </section>
  );
}
