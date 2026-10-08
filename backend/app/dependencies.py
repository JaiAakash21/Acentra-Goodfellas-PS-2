"""RBAC-ready auth dependencies.

AUTH_MODE=dev       -> header `X-User-Id: USR-1001` (demo/hackathon only, clearly not production auth)
AUTH_MODE=firebase  -> `Authorization: Bearer <Firebase ID token>`; the verified uid is mapped to users/*
Member 4 only needs to flip AUTH_MODE; routes and services depend on `get_current_user` alone.
"""
from __future__ import annotations

import hmac

from fastapi import Depends, Request

from app.config import get_settings
from app.errors import Forbidden, Unauthorized
from app.services.audit_service import VOICE_AGENT, Actor
from app.store import get_store


def get_store_dep():
    return get_store()


def authenticate(headers, store) -> dict:
    s = get_settings()
    user = None
    if s.auth_mode == "firebase":
        auth = headers.get("authorization", "")
        if not auth.lower().startswith("bearer "):
            raise Unauthorized("Missing bearer token.")
        from firebase_admin import auth as fb_auth
        from app.firebase_config import init_firebase
        init_firebase()
        try:
            decoded = fb_auth.verify_id_token(auth[7:].strip())
        except Exception as e:
            raise Unauthorized("Invalid or expired token.") from e
        found = store.list("users", {"firebase_uid": decoded["uid"]})
        user = found[0] if found else None
    else:
        uid = headers.get("x-user-id")
        if not uid:
            raise Unauthorized("Missing X-User-Id header (AUTH_MODE=dev).")
        user = store.get(f"users/{uid}")
    if user is None or not user.get("active", True):
        raise Unauthorized("Unknown or inactive user.")
    return user


def get_current_user(request: Request, store=Depends(get_store_dep)) -> dict:
    return authenticate(request.headers, store)


def voice_principal(request: Request, store=Depends(get_store_dep)) -> Actor:
    """Voice agent authenticates with a shared secret; coordinators/admins may also post (manual testing)."""
    key = request.headers.get("x-voice-webhook-key")
    expected = get_settings().voice_webhook_key
    if key is not None:
        if expected and hmac.compare_digest(key, expected):
            return VOICE_AGENT
        raise Unauthorized("Invalid voice webhook key.")
    user = authenticate(request.headers, store)
    if user["role"] not in ("COORDINATOR", "ADMIN"):
        raise Forbidden("Only the voice agent, coordinators or admins may post voice callbacks.")
    return Actor(user["user_id"], user["role"])
