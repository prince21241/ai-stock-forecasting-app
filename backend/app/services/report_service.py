"""Deterministic financial report generation (markdown + simple HTML)."""

from datetime import UTC, datetime

from app.schemas.forecast import ForecastResponse
from app.schemas.news import NewsArticle


def build_financial_report_markdown(
    forecast: ForecastResponse,
    articles: list[NewsArticle] | None = None,
) -> str:
    articles = articles or []
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        f"# Financial research report — {forecast.symbol}",
        "",
        f"_Generated {generated}. Educational research only — not investment advice._",
        "",
        "## Snapshot",
        f"- As of: **{forecast.as_of_date.isoformat()}**",
        f"- Latest close: **{forecast.latest_close:.2f}**",
        f"- Predicted next-day return: **{forecast.predicted_return_percent:.3f}%**",
        f"- Predicted next-day price: **{forecast.predicted_price:.2f}**",
        f"- Up probability: **{forecast.probability_up_percent:.1f}%**",
        f"- Signal: **{forecast.signal_status}**",
        f"- Model: **{forecast.model_name}** (`{forecast.model_version}`)",
        "",
        "## Quality metrics",
        f"- Model MAE: {forecast.metrics.model_mae_percent:.3f}%",
        f"- Baseline MAE: {forecast.metrics.baseline_mae_percent:.3f}%",
        f"- Directional accuracy: {forecast.metrics.directional_accuracy_percent:.1f}%",
        f"- Beats baseline: {forecast.metrics.beats_baseline}",
    ]
    if forecast.metrics.brier_score is not None:
        lines.append(f"- Brier score: {forecast.metrics.brier_score:.4f}")
    if forecast.regime:
        lines.extend(
            [
                "",
                "## Regime",
                f"- {forecast.regime.label} (`{forecast.regime.regime}`)",
                f"- Volatility ratio: {forecast.regime.volatility_ratio:.3f}",
                f"- Gates forecast: {forecast.regime.gates_forecast}",
            ]
        )
    if forecast.path_7d:
        lines.extend(["", "## 7-day open/close path"])
        for point in forecast.path_7d:
            lines.append(
                f"- Day {point.day}: open {point.predicted_open:.2f} "
                f"({point.predicted_open_return_percent:+.2f}%), "
                f"close {point.predicted_close:.2f} "
                f"({point.predicted_close_return_percent:+.2f}%)"
            )
    if forecast.backtest:
        lines.extend(
            [
                "",
                "## Walk-forward backtest",
                f"- Strategy Sharpe: {forecast.backtest.strategy_sharpe:.3f}",
                f"- Buy & hold Sharpe: {forecast.backtest.buy_hold_sharpe:.3f}",
                f"- Strategy max drawdown: {forecast.backtest.strategy_max_drawdown_percent:.3f}%",
                f"- Trades: {forecast.backtest.trade_count}",
            ]
        )
    if forecast.transfer_learning:
        tl = forecast.transfer_learning
        lines.extend(
            [
                "",
                "## Transfer learning",
                f"- {tl.message}",
            ]
        )
        if tl.speedup_percent is not None:
            lines.append(f"- Measured fine-tune speedup: {tl.speedup_percent}%")
    if articles:
        lines.extend(["", "## Recent news headlines"])
        for article in articles[:5]:
            lines.append(
                f"- [{article.published_at.date().isoformat()}] {article.title} "
                f"({article.sentiment_label})"
            )
    lines.extend(
        [
            "",
            "## Disclaimer",
            forecast.disclaimer,
        ]
    )
    return "\n".join(lines)


def markdown_to_simple_html(markdown: str) -> str:
    """Minimal markdown subset renderer for dashboard embedding."""
    html_lines: list[str] = []
    for line in markdown.splitlines():
        if line.startswith("# "):
            html_lines.append(f"<h1>{_escape(line[2:])}</h1>")
        elif line.startswith("## "):
            html_lines.append(f"<h2>{_escape(line[3:])}</h2>")
        elif line.startswith("- "):
            content = line[2:]
            content = content.replace("**", "")
            html_lines.append(f"<li>{_escape(content)}</li>")
        elif line.startswith("_") and line.endswith("_"):
            html_lines.append(f"<p><em>{_escape(line.strip('_'))}</em></p>")
        elif line.strip() == "":
            continue
        else:
            html_lines.append(f"<p>{_escape(line)}</p>")
    # Wrap consecutive li tags
    joined = "\n".join(html_lines)
    joined = joined.replace("</li>\n<li>", "</li><li>")
    while "<li>" in joined and "<ul>" not in joined[: joined.find("<li>") + 1]:
        joined = joined.replace("<li>", "<ul><li>", 1)
        # close after last li before next heading/paragraph roughly handled below
        break
    # Simpler: wrap all li blocks
    parts: list[str] = []
    in_list = False
    for raw in joined.split("\n"):
        if raw.startswith("<li>"):
            if not in_list:
                parts.append("<ul>")
                in_list = True
            parts.append(raw)
        else:
            if in_list:
                parts.append("</ul>")
                in_list = False
            parts.append(raw)
    if in_list:
        parts.append("</ul>")
    body = "\n".join(parts)
    return (
        "<article class='financial-report'>"
        f"{body}"
        "</article>"
    )


def _escape(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
