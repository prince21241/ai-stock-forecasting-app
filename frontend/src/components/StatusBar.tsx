import { useEffect, useState } from "react";
import { loadHealth } from "../api/stocks";
import type { HealthResponse } from "../types/stock";

function statusLabel(ok: boolean, warmLabel: string, coldLabel: string) {
  return ok ? warmLabel : coldLabel;
}

function statusClass(ok: boolean) {
  return ok ? "ok" : "bad";
}

export function StatusBar({ lastSyncAt }: { lastSyncAt: Date | null }) {
  const [health, setHealth] = useState<HealthResponse | null>(null);

  useEffect(() => {
    let active = true;
    async function refresh() {
      try {
        const next = await loadHealth();
        if (active) setHealth(next);
      } catch {
        if (active) {
          setHealth({
            status: "unavailable",
            application: "unavailable",
            database: "unavailable",
            redis: "unavailable",
          });
        }
      }
    }
    void refresh();
    const timer = window.setInterval(() => void refresh(), 30_000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const apiOk = health?.application === "healthy";
  const redisOk = health?.redis === "healthy";
  const dbOk = health?.database === "healthy";
  const syncLabel = lastSyncAt
    ? `Last sync ${formatRelative(lastSyncAt)}`
    : "No sync yet";

  return (
    <div className="status-bar" id="ops" aria-label="Platform status">
      <div className="status-pills">
        <span className={`status-pill ${statusClass(apiOk)}`}>
          <i /> API {statusLabel(apiOk, "healthy", "down")}
        </span>
        <span className={`status-pill ${statusClass(redisOk)}`}>
          <i /> Redis {statusLabel(redisOk, "warm", "cold")}
        </span>
        <span className={`status-pill ${statusClass(dbOk)}`}>
          <i /> SQLite {statusLabel(dbOk, "OK", "error")}
        </span>
      </div>
      <div className="status-sync">
        <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
          <path d="M21 12a9 9 0 1 1-2.6-6.3" />
          <path d="M21 3v6h-6" />
        </svg>
        {syncLabel}
      </div>
    </div>
  );
}

function formatRelative(date: Date): string {
  const seconds = Math.max(0, Math.round((Date.now() - date.getTime()) / 1000));
  if (seconds < 60) return `${seconds}s ago`;
  const minutes = Math.round(seconds / 60);
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.round(minutes / 60);
  return `${hours}h ago`;
}
