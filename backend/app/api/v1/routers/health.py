"""Liveness and readiness. Readiness genuinely checks MySQL and migrations."""

from __future__ import annotations

from fastapi import APIRouter, Response, status
from sqlalchemy import text

from app.core.config import get_settings
from app.core.logging import get_logger
from app.db.session import get_engine, verify_mysql_connection

logger = get_logger("carebridge.health")
router = APIRouter(tags=["health"])


@router.get("/health/live", summary="Liveness probe")
def live() -> dict:
    return {"status": "alive", "service": get_settings().app_name}


@router.get("/health/ready", summary="Readiness probe (checks MySQL + migrations)")
def ready(response: Response) -> dict:
    settings = get_settings()
    checks: dict[str, object] = {}
    ok = True

    try:
        info = verify_mysql_connection()
        checks["database"] = {"status": "ok", **info}
    except Exception as exc:  # noqa: BLE001 - surfaced as a safe summary
        ok = False
        checks["database"] = {"status": "error", "detail": type(exc).__name__}

    if ok:
        try:
            with get_engine().connect() as conn:
                rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar()
                tables = conn.execute(
                    text(
                        "SELECT COUNT(*) FROM information_schema.TABLES "
                        "WHERE TABLE_SCHEMA = DATABASE()"
                    )
                ).scalar()
            checks["migrations"] = {"status": "ok", "revision": rev, "table_count": tables}
        except Exception:
            ok = False
            checks["migrations"] = {
                "status": "error",
                "detail": "alembic_version missing — run `alembic upgrade head`",
            }

    engine_mode = settings.effective_extraction_engine
    checks["extraction"] = {
        "status": "ok" if engine_mode != "unavailable" else "degraded",
        "engine": engine_mode,
        "gemini_configured": settings.gemini_configured,
        "note": (
            "Gemini key absent and heuristic fallback disabled; pipeline runs "
            "will stop safely."
            if engine_mode == "unavailable"
            else (
                "Offline deterministic extractor in use. Confidence reflects how "
                "completely each line parsed, so vague wording scores low and is "
                "sent to human review. Development only."
                if engine_mode == "heuristic"
                else "Gemini extraction configured."
            )
        ),
    }

    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ready" if ok else "not_ready", "checks": checks}
