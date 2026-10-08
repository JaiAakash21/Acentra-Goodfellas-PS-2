"""Firebase Admin SDK bootstrap.

* Initialises exactly once per process.
* Credentials come from a *path* in the environment - never from source code.
* Nothing in this module ever returns or logs credential contents.
"""
from __future__ import annotations

from pathlib import Path

import firebase_admin
from firebase_admin import credentials, firestore

from app.config import get_settings


class FirebaseConfigError(RuntimeError):
    pass


def init_firebase() -> firebase_admin.App:
    if firebase_admin._apps:  # already initialised
        return firebase_admin.get_app()

    s = get_settings()
    if not s.credentials_path:
        raise FirebaseConfigError(
            "No Firebase credentials configured. Set GOOGLE_APPLICATION_CREDENTIALS to the path of "
            "your service-account JSON (see .env.example), or set STORE_BACKEND=memory."
        )
    path = Path(s.credentials_path).expanduser()
    if not path.is_file():
        raise FirebaseConfigError(f"Service-account file not found at '{path}'. Check GOOGLE_APPLICATION_CREDENTIALS.")

    cred = credentials.Certificate(str(path))
    options = {"projectId": s.project_id} if s.project_id else None
    return firebase_admin.initialize_app(cred, options)


def get_firestore_client():
    init_firebase()
    return firestore.client()
