"""Access/refresh token handling.

Access tokens are short-lived signed JWTs validated on signature, expiry,
issuer, audience and token type. Refresh tokens are opaque random strings; only
their SHA-256 hash is stored, and they rotate on every use with reuse
detection (a replayed token revokes the whole family).
"""

from __future__ import annotations

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.core.config import get_settings
from app.core.errors import UnauthorizedError

ACCESS_TOKEN_TYPE = "access"
CSRF_COOKIE_NAME = "carebridge_csrf"
ACCESS_COOKIE_NAME = "carebridge_access"
REFRESH_COOKIE_NAME = "carebridge_refresh"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def create_access_token(
    *,
    user_id: int,
    role: str,
    session_id: str,
    patient_id: int | None = None,
    hospital_ids: list[int] | None = None,
    expires_minutes: int | None = None,
) -> tuple[str, datetime]:
    settings = get_settings()
    expires_delta = timedelta(minutes=expires_minutes or settings.access_token_minutes)
    expires_at = _now() + expires_delta
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "sid": session_id,
        "pid": patient_id,
        "hids": hospital_ids or [],
        "typ": ACCESS_TOKEN_TYPE,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": int(_now().timestamp()),
        "exp": int(expires_at.timestamp()),
        "jti": secrets.token_urlsafe(12),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "iss", "aud"]},
        )
    except jwt.ExpiredSignatureError:
        raise UnauthorizedError("Access token has expired.")
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid access token.")

    if payload.get("typ") != ACCESS_TOKEN_TYPE:
        raise UnauthorizedError("Invalid access token type.")
    return payload


def generate_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def refresh_expiry() -> datetime:
    return _now() + timedelta(days=get_settings().refresh_token_days)


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def csrf_matches(header_value: str | None, cookie_value: str | None) -> bool:
    if not header_value or not cookie_value:
        return False
    return secrets.compare_digest(header_value, cookie_value)
