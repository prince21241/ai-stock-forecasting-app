import { useEffect, useMemo, useRef, useState } from "react";
import {
  AreaSeries,
  ColorType,
  CrosshairMode,
  LineSeries,
  LineStyle,
  createChart,
  type BusinessDay,
  type IChartApi,
  type LineData,
  type Time,
} from "lightweight-charts";
import type { ForecastResponse, StockPrice } from "../types/stock";
import { formatModelName } from "../utils/market";

type Range = "1D" | "5D" | "1M" | "6M" | "YTD" | "1Y";

const ranges: Range[] = ["1D", "5D", "1M", "6M", "YTD", "1Y"];

function toBusinessDay(date: string): BusinessDay {
  const [year, month, day] = date.split("-").map(Number);
  return { year, month, day };
}

function addTradingDays(date: string, days: number): string {
  const next = new Date(`${date}T00:00:00Z`);
  let remaining = days;
  while (remaining > 0) {
    next.setUTCDate(next.getUTCDate() + 1);
    const weekday = next.getUTCDay();
    if (weekday !== 0 && weekday !== 6) remaining -= 1;
  }
  return next.toISOString().slice(0, 10);
}

function rangeStart(lastDate: string, range: Range): string | null {
  const date = new Date(`${lastDate}T00:00:00Z`);
  if (range === "1D") {
    date.setUTCDate(date.getUTCDate() - 1);
  } else if (range === "5D") {
    date.setUTCDate(date.getUTCDate() - 7);
  } else if (range === "1M") {
    date.setUTCMonth(date.getUTCMonth() - 1);
  } else if (range === "6M") {
    date.setUTCMonth(date.getUTCMonth() - 6);
  } else if (range === "YTD") {
    return `${date.getUTCFullYear()}-01-01`;
  } else {
    date.setUTCFullYear(date.getUTCFullYear() - 1);
  }
  return date.toISOString().slice(0, 10);
}

export function StockChart({
  rows,
  symbol,
  forecast,
}: {
  rows: StockPrice[];
  symbol: string;
  forecast: ForecastResponse | null;
}) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [range, setRange] = useState<Range>("1M");

  const seriesData = useMemo(() => {
    const ascending = [...rows].sort((a, b) => a.trading_date.localeCompare(b.trading_date));
    const closes = ascending.map<LineData<Time>>((row) => ({
      time: toBusinessDay(row.trading_date),
      value: Number(row.close_price),
    }));

    let forecastLine: LineData<Time>[] = [];
    let upperBand: LineData<Time>[] = [];
    let lowerBand: LineData<Time>[] = [];

    if (forecast && ascending.length) {
      const last = ascending.at(-1)!;
      const lastClose = Number(last.close_price);
      const predicted = forecast.predicted_price;
      const low = forecast.price_range_low;
      const high = forecast.price_range_high;
      const forecastDate = addTradingDays(last.trading_date, 1);
      forecastLine = [
        { time: toBusinessDay(last.trading_date), value: lastClose },
        { time: toBusinessDay(forecastDate), value: predicted },
      ];
      upperBand = [
        { time: toBusinessDay(last.trading_date), value: lastClose },
        { time: toBusinessDay(forecastDate), value: high },
      ];
      lowerBand = [
        { time: toBusinessDay(last.trading_date), value: lastClose },
        { time: toBusinessDay(forecastDate), value: low },
      ];
    }

    return { ascending, closes, forecastLine, upperBand, lowerBand };
  }, [rows, forecast]);

  useEffect(() => {
    if (!containerRef.current || !seriesData.closes.length) return;
    const container = containerRef.current;
    const chart = createChart(container, {
      width: container.clientWidth,
      height: 360,
      layout: {
        background: { type: ColorType.Solid, color: "#ffffff" },
        textColor: "#6b7280",
        fontFamily: "Plus Jakarta Sans, sans-serif",
      },
      grid: {
        vertLines: { color: "#eef2f7" },
        horzLines: { color: "#eef2f7" },
      },
      crosshair: {
        mode: CrosshairMode.Normal,
        vertLine: { color: "#94a3b8", labelBackgroundColor: "#0f766e" },
        horzLine: { color: "#94a3b8", labelBackgroundColor: "#0f766e" },
      },
      rightPriceScale: { borderColor: "#e5e7eb" },
      timeScale: { borderColor: "#e5e7eb", rightOffset: 4, barSpacing: 8 },
    });
    chartRef.current = chart;

    const closeSeries = chart.addSeries(LineSeries, {
      color: "#0f766e",
      lineWidth: 3,
      priceLineVisible: false,
    });
    closeSeries.setData(seriesData.closes);

    if (seriesData.upperBand.length) {
      const upper = chart.addSeries(AreaSeries, {
        lineColor: "rgba(15, 118, 110, 0.35)",
        topColor: "rgba(45, 212, 191, 0.28)",
        bottomColor: "rgba(45, 212, 191, 0.04)",
        lineWidth: 1,
        priceLineVisible: false,
        lastValueVisible: false,
      });
      upper.setData(seriesData.upperBand);
    }

    if (seriesData.forecastLine.length) {
      const forecastSeries = chart.addSeries(LineSeries, {
        color: "#0f766e",
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        priceLineVisible: false,
      });
      forecastSeries.setData(seriesData.forecastLine);
    }

    const observer = new ResizeObserver(([entry]) => {
      chart.applyOptions({ width: entry.contentRect.width });
    });
    observer.observe(container);
    return () => {
      observer.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [seriesData]);

  useEffect(() => {
    const chart = chartRef.current;
    const last = seriesData.ascending.at(-1)?.trading_date;
    if (!chart || !last) return;
    const start = rangeStart(last, range);
    const end = forecast
      ? addTradingDays(last, 1)
      : last;
    chart.timeScale().setVisibleRange({ from: start as Time, to: end as Time });
  }, [seriesData, range, forecast]);

  if (!rows.length) {
    return (
      <div className="panel chart-panel">
        <div className="panel-heading">
          <h3>{symbol} Close Price &amp; Forecast</h3>
        </div>
        <div className="panel-empty tall">Synchronize or load stored records to chart prices.</div>
      </div>
    );
  }

  return (
    <div className="panel chart-panel">
      <div className="panel-heading chart-heading">
        <h3>{symbol} Close Price &amp; Forecast</h3>
        <div className="range-control" aria-label="Chart date range">
          {ranges.map((item) => (
            <button
              key={item}
              type="button"
              className={range === item ? "active" : undefined}
              aria-pressed={range === item}
              onClick={() => setRange(item)}
            >
              {item}
            </button>
          ))}
        </div>
      </div>
      <div ref={containerRef} className="stock-chart" role="img" aria-label={`${symbol} close price and forecast chart`} />
      <div className="chart-legend">
        <span><i className="close" /> Close Price</span>
        <span><i className="forecast" /> Forecast{forecast ? ` (${formatModelName(forecast.model_name)})` : ""}</span>
        <span><i className="band" /> 90% prediction range</span>
      </div>
    </div>
  );
}
