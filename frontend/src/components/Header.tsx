import { Show, SignInButton, SignOutButton, SignUpButton, UserButton, useUser } from "@clerk/react";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", href: "#overview" },
  { id: "watchlist", label: "Watchlist", href: "#watchlist" },
  { id: "forecasts", label: "Forecasts", href: "#forecasts" },
  { id: "news", label: "News", href: "#news" },
  { id: "ops", label: "Ops", href: "#ops" },
] as const;

export function Header({ activeSection = "overview" }: { activeSection?: string }) {
  const { user } = useUser();
  const displayName = user?.firstName || user?.username || user?.primaryEmailAddress?.emailAddress || "Account";

  return (
    <header className="ops-header">
      <div className="ops-header-row">
        <a className="ops-brand" href="#overview" aria-label="Stock Agent Ops home">
          <span className="ops-brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M3 16l5-5 4 4 8-9" />
              <path d="M14 6h7v7" />
            </svg>
          </span>
          <span>STOCK AGENT OPS</span>
        </a>

        <nav className="ops-nav" aria-label="Primary">
          {NAV_ITEMS.map((item) => (
            <a
              key={item.id}
              href={item.href}
              className={activeSection === item.id ? "active" : undefined}
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="ops-user">
          <Show when="signed-out">
            <div className="auth-controls">
              <SignInButton mode="modal">
                <button type="button" className="btn ghost compact">Sign in</button>
              </SignInButton>
              <SignUpButton mode="modal">
                <button type="button" className="btn solid compact">Sign up</button>
              </SignUpButton>
            </div>
          </Show>
          <Show when="signed-in">
            <div className="ops-user-chip">
              <UserButton />
              <span className="ops-user-name">{displayName}</span>
            </div>
            <SignOutButton>
              <button type="button" className="btn text logout">
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
                  <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                  <path d="M16 17l5-5-5-5" />
                  <path d="M21 12H9" />
                </svg>
                Logout
              </button>
            </SignOutButton>
          </Show>
        </div>
      </div>
    </header>
  );
}
