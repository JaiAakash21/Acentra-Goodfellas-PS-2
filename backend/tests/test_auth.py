"""Authentication, token lifecycle and role restrictions."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.models.enums import AuditAction, UserRole
from app.models.ops import AuditLog
from app.security.tokens import ACCESS_COOKIE_NAME, REFRESH_COOKIE_NAME
from tests.conftest import TEST_PASSWORD, auth_headers, login, make_user


def test_login_success_returns_token_and_user(client: TestClient, seeded):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "p1@test.local", "password": TEST_PASSWORD},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["access_token"]
    assert body["csrf_token"]
    assert body["user"]["role"] == "PATIENT"
    assert body["user"]["patient_id"] is not None
    # Cookies are set for browser clients.
    assert ACCESS_COOKIE_NAME in response.cookies
    assert REFRESH_COOKIE_NAME in response.cookies


def test_login_wrong_password_is_401_and_audited(client: TestClient, seeded, db):
    response = client.post(
        "/api/v1/auth/login", json={"email": "p1@test.local", "password": "wrong-password"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"

    events = db.query(AuditLog).filter(AuditLog.action == AuditAction.LOGIN_FAILURE).all()
    assert len(events) == 1
    assert events[0].success is False


def test_login_unknown_email_gives_same_message(client: TestClient, seeded):
    """The endpoint must not reveal which addresses exist."""
    unknown = client.post(
        "/api/v1/auth/login", json={"email": "nobody@test.local", "password": "whatever123"}
    )
    wrong = client.post(
        "/api/v1/auth/login", json={"email": "p1@test.local", "password": "whatever123"}
    )
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json()["error"]["message"] == wrong.json()["error"]["message"]


def test_inactive_account_cannot_log_in(client: TestClient, db, seeded):
    make_user(db, email="gone@test.local", role=UserRole.PATIENT, is_active=False)
    db.commit()
    response = client.post(
        "/api/v1/auth/login", json={"email": "gone@test.local", "password": TEST_PASSWORD}
    )
    assert response.status_code == 401


def test_no_token_is_401_with_no_demo_fallback(client: TestClient, seeded):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_expired_token_rejected(client: TestClient, seeded):
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": str(seeded["patient_user_1"].id),
            "role": "PATIENT",
            "sid": "x",
            "typ": "access",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
            "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired}"})
    assert response.status_code == 401
    assert "expired" in response.json()["error"]["message"].lower()


def test_token_with_wrong_signature_rejected(client: TestClient, seeded):
    settings = get_settings()
    forged = jwt.encode(
        {
            "sub": "1",
            "role": "ADMIN",
            "sid": "x",
            "typ": "access",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        },
        "a-completely-different-secret-value-here",
        algorithm="HS256",
    )
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_token_with_wrong_issuer_rejected(client: TestClient, seeded):
    settings = get_settings()
    bad_issuer = jwt.encode(
        {
            "sub": str(seeded["patient_user_1"].id),
            "role": "PATIENT",
            "sid": "x",
            "typ": "access",
            "iss": "some-other-system",
            "aud": settings.jwt_audience,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {bad_issuer}"})
    assert response.status_code == 401


def test_client_cannot_escalate_role_via_token_claim(client: TestClient, seeded):
    """Role in the token is not trusted; it is re-read from the database."""
    settings = get_settings()
    lying_token = jwt.encode(
        {
            "sub": str(seeded["patient_user_1"].id),
            "role": "ADMIN",  # the patient claims to be an admin
            "sid": "x",
            "typ": "access",
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        },
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    headers = {"Authorization": f"Bearer {lying_token}"}
    assert client.get("/api/v1/auth/me", headers=headers).json()["role"] == "PATIENT"
    assert client.get("/api/v1/admin/users", headers=headers).status_code == 403


def _refresh_with(client: TestClient, raw_token: str):
    """Send one specific refresh token, bypassing the client's cookie jar.

    The endpoint prefers the cookie when both are present, so the jar must be
    cleared for the header to be the token under test.
    """
    client.cookies.clear()
    return client.post("/api/v1/auth/refresh", headers={"X-Refresh-Token": raw_token})


def test_refresh_rotates_and_old_token_is_revoked(client: TestClient, seeded):
    login_response = client.post(
        "/api/v1/auth/login", json={"email": "p1@test.local", "password": TEST_PASSWORD}
    )
    original_refresh = login_response.cookies[REFRESH_COOKIE_NAME]

    first = client.post("/api/v1/auth/refresh")
    assert first.status_code == 200
    rotated = first.cookies[REFRESH_COOKIE_NAME]
    assert rotated != original_refresh

    # Replaying the original refresh token must fail.
    assert _refresh_with(client, original_refresh).status_code == 401


def test_refresh_reuse_revokes_whole_family(client: TestClient, seeded, db):
    login_response = client.post(
        "/api/v1/auth/login", json={"email": "p1@test.local", "password": TEST_PASSWORD}
    )
    original = login_response.cookies[REFRESH_COOKIE_NAME]

    rotated_response = client.post("/api/v1/auth/refresh")
    assert rotated_response.status_code == 200
    current = rotated_response.cookies[REFRESH_COOKIE_NAME]

    # Replaying the already-rotated token is detected as reuse.
    assert _refresh_with(client, original).status_code == 401

    # The family is now revoked, so even the most recent token is rejected.
    assert _refresh_with(client, current).status_code == 401

    events = (
        db.query(AuditLog)
        .filter(AuditLog.action == AuditAction.TOKEN_REUSE_DETECTED)
        .all()
    )
    assert len(events) == 1


def test_logout_revokes_refresh_token(client: TestClient, seeded):
    with TestClient(client.app) as c:
        body = c.post(
            "/api/v1/auth/login", json={"email": "p1@test.local", "password": TEST_PASSWORD}
        ).json()
        headers = {"Authorization": f"Bearer {body['access_token']}"}
        assert c.post("/api/v1/auth/logout", headers=headers).status_code == 200
        assert c.post("/api/v1/auth/refresh").status_code == 401


def test_password_change_requires_current_password(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    response = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(session),
        json={"current_password": "not-it", "new_password": "BrandNewPass123"},
    )
    assert response.status_code == 401


def test_password_change_enforces_policy(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    response = client.post(
        "/api/v1/auth/change-password",
        headers=auth_headers(session),
        json={"current_password": TEST_PASSWORD, "new_password": "short1"},
    )
    assert response.status_code == 422


def test_password_change_revokes_sessions(client: TestClient, seeded):
    with TestClient(client.app) as c:
        body = c.post(
            "/api/v1/auth/login", json={"email": "p1@test.local", "password": TEST_PASSWORD}
        ).json()
        headers = {"Authorization": f"Bearer {body['access_token']}"}
        changed = c.post(
            "/api/v1/auth/change-password",
            headers=headers,
            json={"current_password": TEST_PASSWORD, "new_password": "BrandNewPass123"},
        )
        assert changed.status_code == 200
        assert c.post("/api/v1/auth/refresh").status_code == 401


def test_csrf_required_for_cookie_authenticated_writes(client: TestClient, seeded):
    with TestClient(client.app) as c:
        c.post("/api/v1/auth/login", json={"email": "p1@test.local", "password": TEST_PASSWORD})
        # Cookie present, no CSRF header: rejected.
        no_csrf = c.post("/api/v1/chat/sessions", json={})
        assert no_csrf.status_code == 403
        assert no_csrf.json()["error"]["code"] == "CSRF_FAILED"

        csrf = c.cookies.get("carebridge_csrf")
        with_csrf = c.post(
            "/api/v1/chat/sessions", json={}, headers={"X-CSRF-Token": csrf}
        )
        assert with_csrf.status_code == 201


def test_role_restrictions_enforced(client: TestClient, seeded):
    patient = login(client, "p1@test.local")
    staff = login(client, "staff.a@test.local")
    admin = login(client, "admin@test.local")

    # Patients cannot reach staff or admin surfaces.
    assert client.get("/api/v1/cases", headers=auth_headers(patient)).status_code == 403
    assert client.get("/api/v1/reviews", headers=auth_headers(patient)).status_code == 403
    assert client.get("/api/v1/admin/users", headers=auth_headers(patient)).status_code == 403

    # Hospital staff cannot reach admin-only surfaces.
    assert client.get("/api/v1/admin/users", headers=auth_headers(staff)).status_code == 403
    assert client.get("/api/v1/cases", headers=auth_headers(staff)).status_code == 200

    # Staff cannot complete a task on a patient's behalf.
    assert client.get("/api/v1/tasks/today", headers=auth_headers(staff)).status_code == 403

    # Admins can reach admin surfaces.
    assert client.get("/api/v1/admin/users", headers=auth_headers(admin)).status_code == 200


def test_rate_limit_blocks_repeated_login_attempts(client: TestClient, seeded):
    settings = get_settings()
    last = None
    for _ in range(settings.rate_limit_login_per_minute + 3):
        last = client.post(
            "/api/v1/auth/login", json={"email": "p1@test.local", "password": "bad-password"}
        )
    assert last is not None
    assert last.status_code == 429
    assert last.json()["error"]["code"] == "RATE_LIMITED"
