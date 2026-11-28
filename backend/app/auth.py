"""Verify the Neon session token before accessing account data."""

from urllib.parse import urlsplit

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .config import NEON_AUTH_BASE_URL, NEON_AUTH_JWKS_URL

_bearer = HTTPBearer(auto_error=False)
_auth_url = urlsplit(NEON_AUTH_BASE_URL)
_issuer = f"{_auth_url.scheme}://{_auth_url.netloc}"
_jwks = jwt.PyJWKClient(NEON_AUTH_JWKS_URL, timeout=5) if NEON_AUTH_JWKS_URL else None


def current_owner(credentials: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> str | None:
    if _jwks is None:
        return None  # Standalone SQLite mode.
    if credentials is None:
        raise HTTPException(401, "Sign in to open your workspace.", headers={"WWW-Authenticate": "Bearer"})
    try:
        token = credentials.credentials
        key = _jwks.get_signing_key_from_jwt(token)
        claims = jwt.decode(
            token, key.key, algorithms=["EdDSA"], issuer=_issuer, audience=_issuer,
            options={"require": ["exp", "iss", "aud", "sub", "id", "email"]},
        )
        if not claims["sub"] or len(claims["sub"]) > 255 or claims["id"] != claims["sub"] or not claims["email"]:
            raise jwt.InvalidSubjectError("Invalid account ID")
    except jwt.PyJWKClientConnectionError as exc:
        raise HTTPException(503, "Sign-in verification is temporarily unavailable.") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Your session expired. Sign in again.", headers={"WWW-Authenticate": "Bearer"}) from exc
    return claims["sub"]
