import { companyName } from "../utils/market";
import { StockSearchBar } from "./StockSearchBar";

export function StockToolbar({
  symbol,
  favorites,
  favorite,
  onToggleFavorite,
  disabled,
  onSearch,
  onSync,
  onLoad,
  onTrain,
  onSyncContext,
  onReport,
}: {
  symbol: string;
  favorites: string[];
  favorite: boolean;
  onToggleFavorite: () => void;
  disabled: boolean;
  onSearch: (symbol: string) => void;
  onSync: () => void;
  onLoad: () => void;
  onTrain: () => void;
  onSyncContext: () => void;
  onReport: () => void;
}) {
  const normalized = symbol.trim().toUpperCase() || "—";

  return (
    <div className="stock-toolbar" id="overview">
      <StockSearchBar favorites={favorites} disabled={disabled} onSearch={onSearch} />

      <div className="stock-toolbar-row">
        <div className="stock-identity">
          <div>
            <strong className="symbol-title">{normalized}</strong>
            <span className="company-label">{companyName(normalized)}</span>
          </div>
          <button
            type="button"
            className={`star-button ${favorite ? "active" : ""}`}
            aria-pressed={favorite}
            aria-label={favorite ? "Remove from watchlist" : "Add to watchlist"}
            onClick={onToggleFavorite}
            disabled={!symbol.trim()}
          >
            <svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true">
              <path
                d="M12 3.5l2.7 5.5 6.1.9-4.4 4.3 1 6.1L12 17.8 6.6 20.3l1-6.1L3.2 9.9l6.1-.9L12 3.5z"
                fill={favorite ? "currentColor" : "none"}
                stroke="currentColor"
                strokeWidth="1.8"
              />
            </svg>
          </button>
        </div>
        <div className="stock-actions">
          <button type="button" className="btn ghost" disabled={disabled || !symbol.trim()} onClick={onSync}>Sync</button>
          <button type="button" className="btn ghost" disabled={disabled} onClick={onSyncContext}>Sync context</button>
          <button type="button" className="btn ghost" disabled={disabled || !symbol.trim()} onClick={onLoad}>Load</button>
          <button type="button" className="btn solid" disabled={disabled || !symbol.trim()} onClick={onTrain}>Train forecast</button>
          <button type="button" className="btn ghost" disabled={disabled || !symbol.trim()} onClick={onReport}>Report</button>
        </div>
      </div>
    </div>
  );
}
