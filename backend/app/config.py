import os
from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # Application Info
    APP_NAME: str = "CareBridge Backend"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    
    # Server Binding
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    
    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            if v.startswith("[") and v.endswith("]"):
                import json
                try:
                    return json.loads(v)
                except Exception:
                    pass
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v
    
    # Store Backend & Auth Mode (Member 1 & Member 4)
    STORE_BACKEND: str = "memory"
    AUTH_MODE: str = "dev"
    VOICE_WEBHOOK_KEY: str = "test-key"
    VOICE_CALL_API_ID: str = ""
    VOICE_CALL_PHONE: str = "8825816124"
    VAPI_ASSISTANT_ID: str = "89a740a7-c22a-43cb-a478-a45b74828875"
    VAPI_PHONE_NUMBER_ID: str = "a75bbfc1-eaf3-4c1c-8e36-3251aba61704"
    VOICE_CALLBACK_URL: str = "https://automatically-containers-results-juice.trycloudflare.com/tasks/{task_id}/voice-callback"

    # Database Configuration (PostgreSQL preserved for offline analytics/archival only)
    POSTGRES_ANALYTICS_ENABLED: bool = False
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/carebridge_db"
    )
    
    # Security
    SECRET_KEY: str = "carebridge-hackathon-development-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    
    # Firebase Single Source of Truth Configuration
    FIREBASE_ENABLED: bool = False
    FIREBASE_PROJECT_ID: str = "carebridge-ai-ebd20"
    FIREBASE_AUTH_DOMAIN: str = "carebridge-ai-ebd20.firebaseapp.com"
    FIREBASE_CREDENTIALS_PATH: str = ""
    
    # Member 2: AI / LLM extraction
    OPENAI_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    GEMINI_API_KEY: str = "AQ.Ab8RN6L9W3uZEIrafM8AKaEp-mMXzurqFrE0HZHPNtGfkSb4Uw"
    GEMINI_MODEL: str = "gemini-1.5-flash"
    
    # Telephony Integrations
    VOICE_CALLBACK_API_KEY: str = ""
    VOICE_CALLBACK_WEBHOOK_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def store_backend(self) -> str:
        env_val = os.getenv("STORE_BACKEND")
        if env_val:
            return env_val.lower()
        return "firestore" if self.FIREBASE_ENABLED else "memory"

    @property
    def project_id(self) -> str:
        return self.FIREBASE_PROJECT_ID

    @property
    def credentials_path(self) -> str:
        raw = self.FIREBASE_CREDENTIALS_PATH or os.getenv("GOOGLE_APPLICATION_CREDENTIALS") or ""
        if not raw:
            return ""
        if os.path.isabs(raw):
            return raw
        workspace_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        for base in [os.getcwd(), workspace_dir, os.path.join(workspace_dir, "backend")]:
            candidate = os.path.normpath(os.path.join(base, raw))
            if os.path.exists(candidate):
                return candidate
        return os.path.normpath(os.path.join(os.getcwd(), raw))

    @property
    def auth_mode(self) -> str:
        return os.getenv("AUTH_MODE", self.AUTH_MODE).lower()

    @property
    def voice_webhook_key(self) -> str:
        return os.getenv("VOICE_WEBHOOK_KEY", self.VOICE_WEBHOOK_KEY)

    @property
    def voice_call_api_id(self) -> str:
        return os.getenv("VOICE_CALL_API_ID", self.VOICE_CALL_API_ID)

    @property
    def voice_call_phone(self) -> str:
        return os.getenv("VOICE_CALL_PHONE", self.VOICE_CALL_PHONE)

    @property
    def vapi_assistant_id(self) -> str:
        return os.getenv("VAPI_ASSISTANT_ID", self.VAPI_ASSISTANT_ID)

    @property
    def vapi_phone_number_id(self) -> str:
        return os.getenv("VAPI_PHONE_NUMBER_ID", self.VAPI_PHONE_NUMBER_ID)

    @property
    def voice_callback_url(self) -> str:
        return os.getenv("VOICE_CALLBACK_URL", self.VOICE_CALLBACK_URL)

    @property
    def cors_origins(self) -> List[str]:
        if isinstance(self.CORS_ORIGINS, list):
            return self.CORS_ORIGINS
        return [self.CORS_ORIGINS]


settings = Settings()


def get_settings() -> Settings:
    return settings
