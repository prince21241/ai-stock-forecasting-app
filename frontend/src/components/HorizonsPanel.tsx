import type { ForecastResponse } from "../types/stock";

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
            const isVol = horizon.horizon === "volatility";
            const value = isVol
              ? horizon.predicted_volatility_percent
              : horizon.predicted_return_percent;
            const label = isVol ? "Forecast Volatility" : `Forecast % Change (${horizon.horizon})`;
            return (
              <li key={horizon.horizon}>
                <span>{label}</span>
                <strong className={!isVol && value != null && value < 0 ? "down" : !isVol ? "up" : undefined}>
                  {value == null
                    ? "—"
                    : `${!isVol && value >= 0 ? "+" : ""}${value.toFixed(1)}%`}
                </strong>
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
