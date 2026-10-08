from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.config import settings
from backend.app.api.router import api_router
from backend.app.api.health import router as health_router
from backend.app.integrations.firebase import init_firebase, get_firebase_status


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context:
    Initializes canonical Firebase Firestore operational database.
    PostgreSQL is strictly isolated for offline analytics/archival.
    """
    # Initialize canonical Firebase / Firestore provider
    init_firebase()

    # Relational analytics scaffolding (non-operational)
    if settings.POSTGRES_ANALYTICS_ENABLED:
        try:
            from backend.app.db.session import engine
            from backend.app.models.base import Base
            Base.metadata.create_all(bind=engine)
        except Exception as e:
            print(f"[CareBridge Analytics] Note: Relational schema creation skipped: {e}")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="CareBridge Agentic Hospital Discharge & Follow-up Coordinator Backend",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Direct root health endpoint
app.include_router(health_router)

# Mount API v1 router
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
