export type StockOption = {
  symbol: string;
  name: string;
};

export const STOCK_CATALOG: StockOption[] = [
  { symbol: "AAPL", name: "Apple Inc" },
  { symbol: "MSFT", name: "Microsoft Corp" },
  { symbol: "NVDA", name: "NVIDIA Corp" },
  { symbol: "GOOGL", name: "Alphabet Inc" },
  { symbol: "AMZN", name: "Amazon.com Inc" },
  { symbol: "META", name: "Meta Platforms" },
  { symbol: "TSLA", name: "Tesla Inc" },
  { symbol: "JPM", name: "JPMorgan Chase" },
  { symbol: "V", name: "Visa Inc" },
  { symbol: "BRK.B", name: "Berkshire Hathaway" },
  { symbol: "UNH", name: "UnitedHealth Group" },
  { symbol: "XOM", name: "Exxon Mobil" },
  { symbol: "JNJ", name: "Johnson & Johnson" },
  { symbol: "WMT", name: "Walmart Inc" },
  { symbol: "MA", name: "Mastercard Inc" },
  { symbol: "PG", name: "Procter & Gamble" },
  { symbol: "HD", name: "Home Depot" },
  { symbol: "COST", name: "Costco Wholesale" },
  { symbol: "AVGO", name: "Broadcom Inc" },
  { symbol: "NFLX", name: "Netflix Inc" },
  { symbol: "AMD", name: "Advanced Micro Devices" },
  { symbol: "CRM", name: "Salesforce Inc" },
  { symbol: "ORCL", name: "Oracle Corp" },
  { symbol: "INTC", name: "Intel Corp" },
  { symbol: "DIS", name: "Walt Disney Co" },
  { symbol: "BAC", name: "Bank of America" },
  { symbol: "KO", name: "Coca-Cola Co" },
  { symbol: "PEP", name: "PepsiCo Inc" },
  { symbol: "CSCO", name: "Cisco Systems" },
  { symbol: "ADBE", name: "Adobe Inc" },
];

const COMPANY_NAMES: Record<string, string> = Object.fromEntries(
  STOCK_CATALOG.map((item) => [item.symbol, item.name]),
);

export function companyName(symbol: string): string {
  return COMPANY_NAMES[symbol.toUpperCase()] ?? "Listed equity";
}

export function searchStocks(query: string, extras: string[] = [], limit = 8): StockOption[] {
  const normalized = query.trim().toUpperCase();
  const extraOptions = extras.map((symbol) => ({
    symbol: symbol.toUpperCase(),
    name: companyName(symbol),
  }));
  const catalog = new Map<string, StockOption>();
  for (const item of [...STOCK_CATALOG, ...extraOptions]) {
    catalog.set(item.symbol, item);
  }
  const options = [...catalog.values()];
  if (!normalized) return options.slice(0, limit);

  const scored = options
    .map((item) => {
      const symbol = item.symbol.toUpperCase();
      const name = item.name.toUpperCase();
      let score = -1;
      if (symbol === normalized) score = 300;
      else if (symbol.startsWith(normalized)) score = 200;
      else if (symbol.includes(normalized)) score = 120;
      else if (name.startsWith(normalized)) score = 100;
      else if (name.includes(normalized)) score = 60;
      return { item, score };
    })
    .filter((entry) => entry.score >= 0)
    .sort((a, b) => b.score - a.score || a.item.symbol.localeCompare(b.item.symbol));

  const results = scored.slice(0, limit).map((entry) => entry.item);
  if (
    /^[A-Z0-9.-]{1,15}$/.test(normalized) &&
    !results.some((item) => item.symbol === normalized)
  ) {
    results.unshift({ symbol: normalized, name: "Search this symbol" });
  }
  return results.slice(0, limit);
}

export function formatModelName(name: string): string {
  return name.replaceAll("_", " ");
}

export function dailyChangePercent(latestClose: number, previousClose: number | null): number | null {
  if (previousClose == null || previousClose === 0) return null;
  return ((latestClose - previousClose) / previousClose) * 100;
}
