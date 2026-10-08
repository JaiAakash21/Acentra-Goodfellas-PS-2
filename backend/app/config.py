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
    
    # Telephony Integrations
    VOICE_CALLBACK_API_KEY: str = ""
    VOICE_CALLBACK_WEBHOOK_URL: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
