from fastapi import APIRouter
from backend.app.api.health import router as health_router
from backend.app.api.cases import router as cases_router
from backend.app.api.tasks import router as tasks_router
from backend.app.api.reviews import router as reviews_router
from backend.app.api.providers import router as providers_router
from backend.app.api.audit import router as audit_router
from backend.app.api.execution_summary import router as execution_summary_router
from backend.app.api.voice_callback import router as voice_callback_router
from backend.app.api.voice_call import router as voice_call_router
from backend.app.api.knowledge import router as knowledge_router
from backend.app.api.firebase_health import router as firebase_health_router
from backend.app.api.instructions import router as instructions_router
from backend.app.api.intelligence import router as intelligence_router

api_router = APIRouter()

# Core health endpoint mounted at API prefix
api_router.include_router(health_router)

# Resource routers
api_router.include_router(cases_router)
api_router.include_router(instructions_router)
api_router.include_router(tasks_router)
api_router.include_router(reviews_router)
api_router.include_router(providers_router)
api_router.include_router(audit_router)
api_router.include_router(execution_summary_router)
api_router.include_router(voice_callback_router)
api_router.include_router(voice_call_router)
api_router.include_router(knowledge_router)
api_router.include_router(firebase_health_router)
api_router.include_router(intelligence_router)
