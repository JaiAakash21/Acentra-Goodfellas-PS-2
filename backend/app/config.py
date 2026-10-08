"""Runtime settings. Read from the environment on every call (cheap, test-friendly)."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    store_backend: str
    project_id: str | None
    credentials_path: str | None
    auth_mode: str
    voice_webhook_key: str
    cors_origins: list[str]


def get_settings() -> Settings:
    origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o.strip()]
    if "*" in origins:
        raise RuntimeError("CORS_ORIGINS must list explicit origins; '*' is not allowed.")
    return Settings(
        store_backend=os.getenv("STORE_BACKEND", "firestore").lower(),
        project_id=os.getenv("FIREBASE_PROJECT_ID"),
        credentials_path=os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or os.getenv("FIREBASE_CREDENTIALS_PATH"),
        auth_mode=os.getenv("AUTH_MODE", "dev").lower(),
        voice_webhook_key=os.getenv("VOICE_WEBHOOK_KEY", ""),
        cors_origins=origins,
    )
