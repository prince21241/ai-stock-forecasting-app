import { useAuth } from "@clerk/react";
import { Navigate, Outlet } from "react-router-dom";

export function RequireAuth() {
  const { isSignedIn, isLoaded } = useAuth();

  if (!isLoaded) {
    return (
      <div className="auth-boot">
        <p>Loading workspace…</p>
      </div>
    );
  }

  if (!isSignedIn) {
    return <Navigate to="/" replace />;
  }

  return <Outlet />;
}
