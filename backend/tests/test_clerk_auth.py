from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.api.deps import require_clerk_user
from app.core.config import get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache() -> None:
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_clerk_auth_skipped_when_jwks_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLERK_JWKS_URL", "")
    get_settings.cache_clear()
    request = MagicMock()
    result = await require_clerk_user(request, credentials=None)
    assert result is None


@pytest.mark.asyncio
async def test_clerk_auth_requires_bearer_when_jwks_set(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLERK_JWKS_URL", "https://example.test/.well-known/jwks.json")
    get_settings.cache_clear()
    request = MagicMock()
    with pytest.raises(HTTPException) as exc_info:
        await require_clerk_user(request, credentials=None)
    assert exc_info.value.status_code == 401


@pytest.mark.asyncio
async def test_clerk_auth_rejects_non_bearer(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CLERK_JWKS_URL", "https://example.test/.well-known/jwks.json")
    get_settings.cache_clear()
    request = MagicMock()
    credentials = SimpleNamespace(scheme="Basic", credentials="x")
    with pytest.raises(HTTPException) as exc_info:
        await require_clerk_user(request, credentials=credentials)
    assert exc_info.value.status_code == 401
