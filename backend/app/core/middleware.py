"""Correlation IDs, request logging, CSRF enforcement and body-size limits."""

from __future__ import annotations

import time

from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import get_settings
from app.core.logging import (
    actor_ctx,
    correlation_id_ctx,
    get_logger,
    new_correlation_id,
)
from app.security.tokens import ACCESS_COOKIE_NAME, CSRF_COOKIE_NAME, csrf_matches

logger = get_logger("carebridge.request")

SAFE_METHODS = {"GET", "HEAD", "OPTIONS", "TRACE"}
CSRF_HEADER = "X-CSRF-Token"


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        incoming = request.headers.get("X-Correlation-Id")
        cid = (incoming or new_correlation_id())[:64]
        token = correlation_id_ctx.set(cid)
        actor_token = actor_ctx.set("anonymous")
        started = time.perf_counter()
        try:
            response = await call_next(request)
        finally:
            duration_ms = int((time.perf_counter() - started) * 1000)
            logger.info(
                f"{request.method} {request.url.path}",
                extra={"event": "http_request", "duration_ms": duration_ms},
            )
            correlation_id_ctx.reset(token)
            actor_ctx.reset(actor_token)
        response.headers["X-Correlation-Id"] = cid
        return response


class CsrfMiddleware(BaseHTTPMiddleware):
    """Double-submit CSRF, enforced only for cookie-authenticated writes.

    A request carrying an Authorization: Bearer header is not cookie-driven and
    is therefore not vulnerable to CSRF, so it is exempt.
    """

    async def dispatch(self, request: Request, call_next):
        if request.method in SAFE_METHODS:
            return await call_next(request)

        path = request.url.path
        exempt_suffixes = ("/auth/login", "/auth/refresh")
        if any(path.endswith(sfx) for sfx in exempt_suffixes):
            return await call_next(request)

        has_bearer = (request.headers.get("Authorization") or "").lower().startswith("bearer ")
        has_access_cookie = ACCESS_COOKIE_NAME in request.cookies
        if has_access_cookie and not has_bearer:
            if not csrf_matches(
                request.headers.get(CSRF_HEADER), request.cookies.get(CSRF_COOKIE_NAME)
            ):
                return JSONResponse(
                    status_code=status.HTTP_403_FORBIDDEN,
                    content={
                        "error": {
                            "code": "CSRF_FAILED",
                            "message": "Missing or invalid CSRF token.",
                            "details": {},
                            "correlation_id": correlation_id_ctx.get(),
                        }
                    },
                )
        return await call_next(request)


class BodySizeLimitMiddleware(BaseHTTPMiddleware):
    """Reject oversized uploads before they are buffered."""

    async def dispatch(self, request: Request, call_next):
        max_bytes = get_settings().upload_max_bytes
        content_length = request.headers.get("content-length")
        if content_length and content_length.isdigit() and int(content_length) > max_bytes:
            return JSONResponse(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                content={
                    "error": {
                        "code": "PAYLOAD_TOO_LARGE",
                        "message": f"Request body exceeds the {max_bytes // (1024 * 1024)} MB limit.",
                        "details": {},
                        "correlation_id": correlation_id_ctx.get(),
                    }
                },
            )
        return await call_next(request)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault(
            "Cache-Control", "no-store" if request.url.path.startswith("/api") else "no-cache"
        )
        return response
