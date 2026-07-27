import type { ForecastResponse, StockListResponse } from "../types/stock";
import { dailyChangePercent } from "../utils/market";

const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
});

export function MetricCards({
  result,
  forecast,
}: {
  result: StockListResponse | null;
  forecast: ForecastResponse | null;
}) {
  const ascending = result
    ? [...result.data].sort((a, b) => a.trading_date.localeCompare(b.trading_date))
    : [];
  const latest = ascending.at(-1);
  const previous = ascending.at(-2);
  const close = latest ? Number(latest.close_price) : null;
  const change = close != null
    ? dailyChangePercent(close, previous ? Number(previous.close_price) : null)
    : null;
  const qualified = forecast?.signal_status === "qualified";

  return (
    <section className="metric-row" aria-label="Stock metrics">
      <article className="metric-card">
        <span>Close Price</span>
        <strong>{close != null ? money.format(close) : "—"}</strong>
      </article>
      <article className="metric-card">
        <span>1D Change</span>
        <strong className={change == null ? undefined : change >= 0 ? "up" : "down"}>
          {change == null ? "—" : `${change >= 0 ? "+" : ""}${change.toFixed(1)}%`}
        </strong>
        {change != null && <em className={change >= 0 ? "up" : "down"}>1D</em>}
      </article>
      <article className={`metric-card ${forecast ? (qualified ? "pass" : "warn") : ""}`}>
        <span>Forecast Status</span>
        <strong className={forecast ? (qualified ? "up" : "warn-text") : undefined}>
          {forecast ? (qualified ? "✓ Forecast qualified" : "No signal") : "—"}
        </strong>
      </article>
    </section>
  );
}
