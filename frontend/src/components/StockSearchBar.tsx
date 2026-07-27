import { useEffect, useId, useRef, useState } from "react";
import { searchStocks, type StockOption } from "../utils/market";

export function StockSearchBar({
  favorites = [],
  disabled = false,
  onSearch,
}: {
  favorites?: string[];
  disabled?: boolean;
  onSearch: (symbol: string) => void;
}) {
  const listId = useId();
  const rootRef = useRef<HTMLDivElement>(null);
  const [query, setQuery] = useState("");
  const [open, setOpen] = useState(false);
  const [activeIndex, setActiveIndex] = useState(0);
  const suggestions = searchStocks(query, favorites);

  useEffect(() => {
    function onPointerDown(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onPointerDown);
    return () => document.removeEventListener("mousedown", onPointerDown);
  }, []);

  function choose(option: StockOption) {
    setQuery(option.symbol);
    setOpen(false);
    onSearch(option.symbol);
  }

  function submit() {
    const next = (suggestions[activeIndex]?.symbol ?? query).trim().toUpperCase();
    if (!next) return;
    setQuery(next);
    setOpen(false);
    onSearch(next);
  }

  return (
    <div className="stock-search" ref={rootRef}>
      <form
        className="stock-search-form"
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <label className="sr-only" htmlFor="stock-search-input">Search stocks</label>
        <span className="stock-search-icon" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2">
            <circle cx="11" cy="11" r="7" />
            <path d="M20 20l-3.5-3.5" />
          </svg>
        </span>
        <input
          id="stock-search-input"
          value={query}
          disabled={disabled}
          placeholder="Search stocks (AAPL, MSFT, NVDA…)"
          autoComplete="off"
          spellCheck={false}
          maxLength={15}
          role="combobox"
          aria-expanded={open}
          aria-controls={listId}
          aria-autocomplete="list"
          onFocus={() => setOpen(true)}
          onChange={(event) => {
            setQuery(event.target.value.toUpperCase());
            setOpen(true);
            setActiveIndex(0);
          }}
          onKeyDown={(event) => {
            if (!open && (event.key === "ArrowDown" || event.key === "ArrowUp")) {
              setOpen(true);
              return;
            }
            if (event.key === "ArrowDown") {
              event.preventDefault();
              setActiveIndex((index) => Math.min(index + 1, Math.max(suggestions.length - 1, 0)));
            } else if (event.key === "ArrowUp") {
              event.preventDefault();
              setActiveIndex((index) => Math.max(index - 1, 0));
            } else if (event.key === "Escape") {
              setOpen(false);
            }
          }}
        />
        <button type="submit" className="btn solid compact" disabled={disabled || !query.trim()}>
          Search
        </button>
      </form>

      {open && suggestions.length > 0 && (
        <ul className="stock-search-results" id={listId} role="listbox">
          {suggestions.map((option, index) => (
            <li key={option.symbol} role="option" aria-selected={index === activeIndex}>
              <button
                type="button"
                className={index === activeIndex ? "active" : undefined}
                onMouseEnter={() => setActiveIndex(index)}
                onClick={() => choose(option)}
              >
                <strong>{option.symbol}</strong>
                <span>{option.name}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
