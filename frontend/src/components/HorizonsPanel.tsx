import type { ForecastResponse } from "../types/stock";

function formatHorizonValue(horizon: NonNullable<ForecastResponse["horizons"]>[number]): string {
  if (horizon.horizon === "volatility") {
    return horizon.predicted_volatility_percent == null
      ? "—"
      : `${horizon.predicted_volatility_percent.toFixed(1)}%`;
  }
  if (horizon.horizon === "risk_adjusted") {
    return horizon.predicted_value == null ? "—" : horizon.predicted_value.toFixed(2);
  }
  if (horizon.horizon === "threshold_hit") {
    return horizon.probability_up_percent == null
      ? "—"
      : `${horizon.probability_up_percent.toFixed(0)}%`;
  }
  if (horizon.horizon === "max_drawdown_5d") {
    return horizon.predicted_value == null
      ? "—"
      : `${horizon.predicted_value.toFixed(1)}%`;
  }
  const value = horizon.predicted_return_percent;
  if (value == null) return "—";
  return `${value >= 0 ? "+" : ""}${value.toFixed(1)}%`;
}

export function HorizonsPanel({ forecast }: { forecast: ForecastResponse | null }) {
  const horizons = forecast?.horizons ?? [];

  return (
    <section className="panel">
      <div className="panel-heading">
        <h3>Horizons</h3>
      </div>
      {!horizons.length ? (
        <p className="panel-empty">Multi-horizon forecasts appear after training.</p>
      ) : (
        <ul className="horizons-list">
          {horizons.map((horizon) => {
            const value = formatHorizonValue(horizon);
            const numeric =
              horizon.predicted_return_percent ??
              (horizon.horizon === "max_drawdown_5d" ? horizon.predicted_value : null);
            return (
              <li key={horizon.horizon}>
                <span>{horizon.label}</span>
                <strong
                  className={
                    numeric != null && numeric < 0
                      ? "down"
                      : numeric != null
                        ? "up"
                        : undefined
                  }
                >
                  {value}
                </strong>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
