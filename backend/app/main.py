import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.errors import AppError
from app.routes import audit, cases, providers, reviews, tasks, users, voice
from app.store import get_store

log = logging.getLogger("carebridge")

app = FastAPI(title="CareBridge AI Backend", version="1.0.0",
              description="AI proposes -> rules validate -> humans decide -> the system remembers. "
                          "Synthetic data only; not a production HIPAA-compliant system.")

app.add_middleware(CORSMiddleware, allow_origins=get_settings().cors_origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
                   allow_headers=["Authorization", "Content-Type", "X-User-Id", "X-Voice-Webhook-Key"])


def _err(status: int, code: str, message: str, details=None):
    body = {"success": False, "error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


@app.exception_handler(AppError)
async def app_error(_: Request, exc: AppError):
    return _err(exc.status_code, exc.code, exc.message)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
    return _err(422, "VALIDATION_ERROR", "Request validation failed.", details)


@app.exception_handler(Exception)
async def unhandled(_: Request, exc: Exception):
    log.error("Unhandled %s", type(exc).__name__)  # class only: never log payloads (may hold patient text)
    return _err(500, "INTERNAL_ERROR", "Something went wrong.")


@app.get("/health", tags=["health"])
def health():
    try:
        store = get_store()
        connected = store.ping()
        backend = store.backend
    except Exception:
        connected, backend = False, "unconfigured"
    return {"status": "ok" if connected else "degraded",
            "database": "connected" if connected else "unavailable", "backend": backend}


for r in (users.router, cases.router, tasks.router, voice.router, reviews.router, audit.router, providers.router):
    app.include_router(r)
