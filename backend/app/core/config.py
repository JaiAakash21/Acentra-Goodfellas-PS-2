"""Application configuration with strict startup validation.

MySQL is the only supported application datastore. If the DATABASE_URL is
missing or points at anything other than MySQL, startup fails loudly rather
than silently degrading to SQLite/JSON.
"""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent


class ConfigurationError(RuntimeError):
    """Raised when the runtime environment is not safe to start with."""


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(BACKEND_ROOT / ".env", REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- Environment -----------------------------------------------------
    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "CareBridge"
    api_prefix: str = "/api/v1"
    frontend_url: str = "http://localhost:3000"
    cors_origins: str = "http://localhost:3000"

    # --- Database --------------------------------------------------------
    database_url: str = ""
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_recycle: int = 1800

    # --- Auth ------------------------------------------------------------
    jwt_secret: str = ""
    jwt_algorithm: str = "HS256"
    jwt_issuer: str = "carebridge"
    jwt_audience: str = "carebridge-app"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cookie_secure: bool = False
    cookie_domain: str | None = None
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    # --- Uploads ---------------------------------------------------------
    upload_max_mb: int = 10
    storage_dir: str = str(BACKEND_ROOT / "storage")

    # --- LLM -------------------------------------------------------------
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_timeout_seconds: int = 60
    gemini_max_retries: int = 2
    # gemini  -> real Gemini extraction (requires GEMINI_API_KEY)
    # heuristic -> deterministic, clearly-labelled offline extractor used when
    #              no API key is configured. Everything it produces is marked
    #              low confidence so the safety gate sends more items to human
    #              review. It is never silently substituted for Gemini.
    extraction_engine: Literal["gemini", "heuristic"] = "gemini"
    allow_heuristic_fallback: bool = False

    # --- Rate limiting ---------------------------------------------------
    rate_limit_login_per_minute: int = 10
    rate_limit_sensitive_per_minute: int = 30

    # --- Misc ------------------------------------------------------------
    default_timezone: str = "Asia/Kolkata"
    log_level: str = "INFO"
    seed_demo_accounts: bool = True

    @field_validator("database_url")
    @classmethod
    def _validate_database_url(cls, v: str) -> str:
        if not v:
            return v
        lowered = v.lower()
        if lowered.startswith(("sqlite", "postgres", "mongodb", "firebase")):
            raise ValueError(
                "CareBridge requires MySQL. Refusing to start with a non-MySQL "
                f"DATABASE_URL ({lowered.split(':', 1)[0]})."
            )
        if not lowered.startswith("mysql"):
            raise ValueError("DATABASE_URL must be a mysql+pymysql:// URL.")
        return v

    # --- Derived ---------------------------------------------------------
    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_test(self) -> bool:
        return self.app_env == "test"

    @property
    def upload_max_bytes(self) -> int:
        return self.upload_max_mb * 1024 * 1024

    @property
    def storage_path(self) -> Path:
        p = Path(self.storage_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def effective_extraction_engine(self) -> str:
        """Which extractor will actually run.

        Never silently downgrades: heuristic is only used when the operator
        explicitly selected it, or explicitly allowed fallback.
        """
        if self.extraction_engine == "heuristic":
            return "heuristic"
        if self.gemini_configured:
            return "gemini"
        if self.allow_heuristic_fallback:
            return "heuristic"
        return "unavailable"

    def validate_runtime(self) -> list[str]:
        """Hard-fail on unsafe config. Returns a list of non-fatal warnings."""
        problems: list[str] = []
        warnings: list[str] = []

        if not self.database_url:
            problems.append(
                "DATABASE_URL is not set. CareBridge requires MySQL and will not "
                "fall back to SQLite or a JSON file."
            )
        if not self.jwt_secret:
            problems.append("JWT_SECRET is not set.")
        elif len(self.jwt_secret) < 32:
            if self.app_env in ("production", "staging"):
                problems.append("JWT_SECRET must be at least 32 characters.")
            else:
                warnings.append("JWT_SECRET is short; use >=32 chars outside development.")

        if self.app_env == "production":
            if not self.cookie_secure:
                problems.append("COOKIE_SECURE must be true in production.")
            if self.seed_demo_accounts:
                problems.append("SEED_DEMO_ACCOUNTS must be false in production.")
            if self.allow_heuristic_fallback:
                problems.append(
                    "ALLOW_HEURISTIC_FALLBACK must be false in production; the "
                    "heuristic extractor is a development aid only."
                )

        engine = self.effective_extraction_engine
        if engine == "unavailable":
            warnings.append(
                "No GEMINI_API_KEY configured and heuristic fallback is disabled. "
                "Pipeline runs will fail safely with EXTRACTION_UNAVAILABLE until a "
                "key is set or EXTRACTION_ENGINE=heuristic is chosen explicitly."
            )
        elif engine == "heuristic":
            warnings.append(
                "Extraction engine is HEURISTIC (no LLM). Output is clearly labelled, "
                "and confidence reflects how completely each line parsed, so vague "
                "wording is routed to human review. Development only."
            )

        if problems:
            raise ConfigurationError(
                "Invalid CareBridge configuration:\n  - " + "\n  - ".join(problems)
            )
        return warnings


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


def generate_secret(length: int = 48) -> str:
    return secrets.token_urlsafe(length)
