export type WatchlistQuote = {
  symbol: string;
  close: number | null;
  changePercent: number | null;
};

const money = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
});

export function WatchlistPanel({
  favorites,
  quotes,
  activeSymbol,
  onSelect,
}: {
  favorites: string[];
  quotes: Record<string, WatchlistQuote>;
  activeSymbol: string;
  onSelect: (symbol: string) => void;
}) {
  return (
    <section className="panel" id="watchlist">
      <div className="panel-heading">
        <h3>Watchlist</h3>
        <a href="#watchlist">View all</a>
      </div>
      {favorites.length === 0 ? (
        <p className="panel-empty">Star a symbol to save it here. Favorites sync with your Clerk account when signed in.</p>
      ) : (
        <table className="watchlist-table">
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Close</th>
              <th>1D %</th>
            </tr>
          </thead>
          <tbody>
            {favorites.map((symbol) => {
              const quote = quotes[symbol];
              const change = quote?.changePercent;
              return (
                <tr
                  key={symbol}
                  className={symbol === activeSymbol.toUpperCase() ? "active" : undefined}
                  onClick={() => onSelect(symbol)}
                >
                  <td className="symbol-cell">{symbol}</td>
                  <td>{quote?.close != null ? money.format(quote.close) : "—"}</td>
                  <td className={change == null ? undefined : change >= 0 ? "up" : "down"}>
                    {change == null ? "—" : `${change >= 0 ? "+" : ""}${change.toFixed(1)}%`}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
