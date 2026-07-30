import { SignInButton, SignUpButton, useAuth } from "@clerk/react";
import { useEffect } from "react";
import { useNavigate } from "react-router-dom";

export function WelcomePage() {
  const { isSignedIn, isLoaded } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (isLoaded && isSignedIn) {
      navigate("/dashboard", { replace: true });
    }
  }, [isLoaded, isSignedIn, navigate]);

  return (
    <div className="welcome-shell">
      <div className="welcome-atmosphere" aria-hidden="true" />
      <header className="welcome-top">
        <div className="ops-brand welcome-brand">
          <span className="ops-brand-mark" aria-hidden="true">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2">
              <path d="M3 16l5-5 4 4 8-9" />
              <path d="M14 6h7v7" />
            </svg>
          </span>
          <span>STOCK AGENT OPS</span>
        </div>
      </header>

      <main className="welcome-hero">
        <p className="welcome-kicker">Research console</p>
        <h1 className="welcome-title">STOCK AGENT OPS</h1>
        <p className="welcome-copy">
          Sign in to run walk-forward forecasts, watchlist ranking, and evaluation on your desk.
        </p>
        <div className="welcome-actions">
          <SignInButton mode="modal" forceRedirectUrl="/dashboard" signUpForceRedirectUrl="/dashboard">
            <button type="button" className="btn solid welcome-cta">
              Sign in
            </button>
          </SignInButton>
          <SignUpButton mode="modal" forceRedirectUrl="/dashboard" signInForceRedirectUrl="/dashboard">
            <button type="button" className="btn ghost welcome-cta">
              Create account
            </button>
          </SignUpButton>
        </div>
        <p className="welcome-note">Educational research only. Not investment advice.</p>
      </main>

      <div className="welcome-visual" aria-hidden="true">
        <div className="welcome-chart-mock">
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
          <span />
        </div>
      </div>
    </div>
  );
}
