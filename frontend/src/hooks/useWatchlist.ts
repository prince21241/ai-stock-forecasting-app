import { useCallback, useEffect, useMemo, useState } from "react";
import { useAuth, useUser } from "@clerk/react";

const LOCAL_KEY = "stock-agent-ops-watchlist";

function readLocalWatchlist(): string[] {
  try {
    const raw = localStorage.getItem(LOCAL_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw) as unknown;
    return Array.isArray(parsed)
      ? parsed.filter((item): item is string => typeof item === "string")
      : [];
  } catch {
    return [];
  }
}

export function useWatchlist() {
  const { isSignedIn } = useAuth();
  const { user, isLoaded } = useUser();
  const [localFavorites, setLocalFavorites] = useState(readLocalWatchlist);

  useEffect(() => {
    const onUpdate = () => setLocalFavorites(readLocalWatchlist());
    window.addEventListener("watchlist-updated", onUpdate);
    return () => window.removeEventListener("watchlist-updated", onUpdate);
  }, []);

  const favorites = useMemo(() => {
    if (isSignedIn && user) {
      const meta = user.unsafeMetadata.watchlist;
      if (Array.isArray(meta)) {
        return meta.filter((item): item is string => typeof item === "string");
      }
      return [];
    }
    return localFavorites;
  }, [isSignedIn, user, user?.unsafeMetadata, localFavorites]);

  const toggleFavorite = useCallback(
    async (symbol: string) => {
      const normalized = symbol.trim().toUpperCase();
      if (!normalized) return;
      const next = favorites.includes(normalized)
        ? favorites.filter((item) => item !== normalized)
        : [...favorites, normalized];

      if (isSignedIn && user) {
        await user.update({
          unsafeMetadata: {
            ...user.unsafeMetadata,
            watchlist: next,
          },
        });
        return;
      }
      localStorage.setItem(LOCAL_KEY, JSON.stringify(next));
      setLocalFavorites(next);
    },
    [favorites, isSignedIn, user],
  );

  const isFavorite = useCallback(
    (symbol: string) => favorites.includes(symbol.trim().toUpperCase()),
    [favorites],
  );

  return { favorites, isFavorite, toggleFavorite, isLoaded, isSignedIn: Boolean(isSignedIn) };
}
