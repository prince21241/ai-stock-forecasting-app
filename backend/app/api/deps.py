"""Optional Clerk JWT verification for mutating forecast/stock routes."""

from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings

_bearer = HTTPBearer(auto_error=False)


async def require_clerk_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> str | None:
    """
    When CLERK_JWKS_URL is configured, require a valid Bearer JWT.
    When unset, auth is optional (local educational mode).
    """
    settings = get_settings()
    jwks_url = (settings.clerk_jwks_url or "").strip()
    if not jwks_url:
        return None
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Authentication required.")
    token = credentials.credentials
    try:
        import jwt
        from jwt import PyJWKClient
    except ImportError as exc:  # pragma: no cover
        raise HTTPException(
            status_code=503, detail="PyJWT is required when Clerk auth is enabled."
        ) from exc

    try:
        jwks_client = PyJWKClient(jwks_url)
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        options = {"verify_aud": bool(settings.clerk_audience)}
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=settings.clerk_audience or None,
            options=options,
        )
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired auth token.") from exc
    subject = payload.get("sub")
    if not subject:
        raise HTTPException(status_code=401, detail="Token missing subject.")
    request.state.user_id = subject
    return str(subject)
