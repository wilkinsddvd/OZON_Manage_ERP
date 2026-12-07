from __future__ import annotations

import secrets
import time
from typing import Any

import jwt
from jwt import InvalidTokenError

from .config import get_settings


settings = get_settings()
JWT_ALGORITHM = "HS256"
USER_TOKEN_TYPE = "user"
ADMIN_TOKEN_TYPE = "admin"


def cookie_name(base_name: str, secure: bool) -> str:
    return f"__Host-{base_name}" if secure else base_name


def create_access_token(
    *,
    subject: str,
    token_type: str,
    lifetime_seconds: int,
    audience: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = int(time.time())
    payload: dict[str, Any] = {
        "sub": str(subject),
        "typ": token_type,
        "iss": settings.jwt_issuer,
        "aud": audience,
        "iat": now,
        "nbf": now,
        "exp": now + lifetime_seconds,
        "jti": secrets.token_urlsafe(24),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.session_secret, algorithm=JWT_ALGORITHM)


def decode_access_token(
    token: str,
    *,
    expected_type: str,
    audience: str,
) -> dict[str, Any]:
    payload = jwt.decode(
        token,
        settings.session_secret,
        algorithms=[JWT_ALGORITHM],
        audience=audience,
        issuer=settings.jwt_issuer,
        leeway=settings.jwt_leeway_seconds,
        options={
            "require": [
                "sub",
                "typ",
                "iss",
                "aud",
                "iat",
                "nbf",
                "exp",
                "jti",
            ]
        },
    )
    if payload.get("typ") != expected_type:
        raise InvalidTokenError("Unexpected token type")
    return payload
