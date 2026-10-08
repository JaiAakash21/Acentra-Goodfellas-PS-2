import os
import sys
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

# Ensure backend directory is in sys.path so both 'app.' and 'backend.app.' imports resolve cleanly
_backend_dir = str(Path(__file__).resolve().parent.parent)
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)
_root_dir = str(Path(__file__).resolve().parent.parent.parent)
if _root_dir not in sys.path:
    sys.path.insert(0, _root_dir)

from backend.app.config import settings, get_settings
from backend.app.errors import AppError
from backend.app.api.router import api_router
from backend.app.integrations.firebase import init_firebase, get_firebase_status
from app.store import get_store
from app.routes import audit, cases, providers, reviews, tasks, users, voice


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context:
    Initializes canonical Firebase Firestore operational database.
    PostgreSQL is strictly isolated for offline analytics/archival.
    """
    init_firebase()

    if settings.POSTGRES_ANALYTICS_ENABLED:
        try:
            from backend.app.db.session import engine
            from backend.app.models.base import Base
            Base.metadata.create_all(bind=engine)
        except Exception as e:
            print(f"[CareBridge Analytics] Note: Relational schema creation skipped: {e}")

    try:
        from scripts.seed_demo_data import seed
        seed(get_store())
    except Exception:
        try:
            from backend.scripts.seed_demo_data import seed
            seed(get_store())
        except Exception:
            pass

    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="CareBridge Agentic Hospital Discharge & Follow-up Coordinator Backend",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins if isinstance(settings.cors_origins, list) else [settings.cors_origins],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


def _err(status: int, code: str, message: str, details=None):
    body = {"success": False, "error": {"code": code, "message": message}}
    if details:
        body["error"]["details"] = details
    return JSONResponse(status_code=status, content=body)


@app.exception_handler(AppError)
async def app_error_handler(_: Request, exc: AppError):
    return _err(exc.status_code, exc.code, exc.message)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(_: Request, exc: StarletteHTTPException):
    code = getattr(exc, "code", None)
    if not code:
        code = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            422: "UNPROCESSABLE",
        }.get(exc.status_code, "HTTP_ERROR")
    msg = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
    return _err(exc.status_code, code, msg)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()]
    return _err(422, "VALIDATION_ERROR", "Request validation failed.", details)


# Root health endpoint
@app.get("/health", tags=["health"])
def health():
    try:
        store = get_store()
        connected = store.ping()
        backend = store.backend
    except Exception:
        connected, backend = False, "unconfigured"
    return {
        "status": "ok",
        "database": "connected" if connected else "unavailable",
        "backend": backend,
    }


# Mount Member 1 core workflow routers (top-level paths for state machine / frontend)
for r in (users.router, cases.router, tasks.router, voice.router, reviews.router, audit.router, providers.router):
    app.include_router(r)

# Mount Member 4 API v1 router (/api/v1/ prefix)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["Root"])
def root():
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "health_check": "/health",
        "documentation": "/docs",
        "api_v1": settings.API_V1_PREFIX,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host=settings.HOST, port=settings.PORT, reload=settings.DEBUG)
