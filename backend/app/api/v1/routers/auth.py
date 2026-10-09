"""Authentication endpoints.

Browser clients get HttpOnly SameSite cookies plus a readable CSRF token;
non-browser clients may use the returned bearer token. State-changing requests
authenticated by cookie must echo the CSRF token in the X-CSRF-Token header
(enforced by CsrfMiddleware).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.deps import CurrentUser, client_ip, get_current_user
from app.core.errors import UnauthorizedError
from app.db.session import get_db
from app.schemas.auth import (
    ChangePasswordRequest,
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    RefreshResponse,
    SimpleMessage,
)
from app.security.rate_limit import limiter
from app.security.tokens import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    REFRESH_COOKIE_NAME,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_auth_cookies(
    response: Response, *, access_token: str, refresh_token: str, csrf_token: str
) -> None:
    s = get_settings()
    common = {
        "httponly": True,
        "secure": s.cookie_secure,
        "samesite": s.cookie_samesite,
        "domain": s.cookie_domain,
        "path": "/",
    }
    response.set_cookie(
        ACCESS_COOKIE_NAME, access_token, max_age=s.access_token_minutes * 60, **common
    )
    response.set_cookie(
        REFRESH_COOKIE_NAME,
        refresh_token,
        max_age=s.refresh_token_days * 86400,
        **{**common, "path": f"{s.api_prefix}/auth"},
    )
    # CSRF cookie is deliberately readable by JS so the SPA can echo it back.
    response.set_cookie(
        CSRF_COOKIE_NAME,
        csrf_token,
        max_age=s.refresh_token_days * 86400,
        httponly=False,
        secure=s.cookie_secure,
        samesite=s.cookie_samesite,
        domain=s.cookie_domain,
        path="/",
    )


def _clear_auth_cookies(response: Response) -> None:
    s = get_settings()
    response.delete_cookie(ACCESS_COOKIE_NAME, path="/", domain=s.cookie_domain)
    response.delete_cookie(
        REFRESH_COOKIE_NAME, path=f"{s.api_prefix}/auth", domain=s.cookie_domain
    )
    response.delete_cookie(CSRF_COOKIE_NAME, path="/", domain=s.cookie_domain)


@router.post("/login", response_model=LoginResponse, summary="Sign in (any role)")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> LoginResponse:
    ip = client_ip(request)
    s = get_settings()
    limiter.check(f"login:{ip or 'unknown'}", s.rate_limit_login_per_minute)
    limiter.check(f"login-email:{payload.email.lower()}", s.rate_limit_login_per_minute)

    user, access_token, expires_at, raw_refresh, csrf = auth_service.login(
        db,
        email=payload.email,
        password=payload.password,
        ip=ip,
        user_agent=request.headers.get("user-agent"),
    )
    _set_auth_cookies(
        response, access_token=access_token, refresh_token=raw_refresh, csrf_token=csrf
    )
    return LoginResponse(
        access_token=access_token,
        expires_at=expires_at,
        csrf_token=csrf,
        user=CurrentUserResponse(**auth_service.build_current_user_payload(user)),
    )


@router.post("/refresh", response_model=RefreshResponse, summary="Rotate tokens")
def refresh(
    request: Request, response: Response, db: Session = Depends(get_db)
) -> RefreshResponse:
    raw = request.cookies.get(REFRESH_COOKIE_NAME)
    if not raw:
        body_token = request.headers.get("X-Refresh-Token")
        raw = body_token
    if not raw:
        raise UnauthorizedError("No refresh token supplied.")

    ip = client_ip(request)
    limiter.check(f"refresh:{ip or 'unknown'}", get_settings().rate_limit_sensitive_per_minute)

    _user, access_token, expires_at, new_refresh, csrf = auth_service.refresh(
        db,
        raw_refresh_token=raw,
        ip=ip,
        user_agent=request.headers.get("user-agent"),
    )
    _set_auth_cookies(
        response, access_token=access_token, refresh_token=new_refresh, csrf_token=csrf
    )
    return RefreshResponse(access_token=access_token, expires_at=expires_at, csrf_token=csrf)


@router.post("/logout", response_model=SimpleMessage, summary="Sign out")
def logout(
    request: Request,
    response: Response,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimpleMessage:
    auth_service.logout(
        db,
        user_id=current.id,
        raw_refresh_token=request.cookies.get(REFRESH_COOKIE_NAME),
        session_id=current.session_id,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _clear_auth_cookies(response)
    return SimpleMessage(message="Signed out.")


@router.get("/me", response_model=CurrentUserResponse, summary="Current user")
def me(current: CurrentUser = Depends(get_current_user)) -> CurrentUserResponse:
    assert current.user is not None
    return CurrentUserResponse(**auth_service.build_current_user_payload(current.user))


@router.post(
    "/change-password",
    response_model=SimpleMessage,
    status_code=status.HTTP_200_OK,
    summary="Change own password",
)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    current: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SimpleMessage:
    limiter.check(
        f"change-password:{current.id}", get_settings().rate_limit_sensitive_per_minute
    )
    auth_service.change_password(
        db,
        user_id=current.id,
        current_password=payload.current_password,
        new_password=payload.new_password,
        ip=client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _clear_auth_cookies(response)
    return SimpleMessage(message="Password changed. Please sign in again.")
