"""Authentication dependency for Clerk-issued JWTs.

The API trusts only tokens verified against the configured issuer and JWKS.
There is deliberately no production development-token bypass.
"""

from dataclasses import dataclass
from functools import lru_cache

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from nova_core.config import settings

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class Principal:
    user_id: str


@lru_cache(maxsize=1)
def _jwks_client() -> PyJWKClient:
    if not settings.auth_jwks_url:
        raise RuntimeError("AUTH_JWKS_URL is not configured")
    return PyJWKClient(settings.auth_jwks_url, cache_keys=True)


def get_current_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),  # noqa: B008
) -> Principal:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    if not settings.auth_issuer:
        raise HTTPException(status_code=503, detail="Authentication is not configured")

    try:
        signing_key = _jwks_client().get_signing_key_from_jwt(credentials.credentials)
        decode_args = {
            "key": signing_key.key,
            "algorithms": ["RS256"],
            "issuer": settings.auth_issuer,
            "options": {"require": ["sub", "exp", "iss"]},
        }
        if settings.auth_audience:
            decode_args["audience"] = settings.auth_audience
        claims = jwt.decode(credentials.credentials, **decode_args)
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise jwt.InvalidTokenError("Missing subject")
        return Principal(user_id=subject)
    except Exception as exc:
        # Never return token contents or cryptographic details to the client.
        raise HTTPException(status_code=401, detail="Invalid or unverifiable access token") from exc
