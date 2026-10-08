from fastapi import APIRouter
from backend.app.integrations.firebase import get_firebase_status

router = APIRouter(prefix="/integrations/firebase", tags=["Integrations"])


@router.get("/health", summary="Check Firebase and Firestore service status")
def firebase_health():
    """
    Returns operational status of Firebase Admin SDK and Firestore canonical persistence.
    Does not expose private keys, credentials, or project secrets.
    """
    return get_firebase_status()
