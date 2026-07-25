"""
Application configuration.

All configuration is environment-based via Pydantic Settings. Nothing
here is hardcoded — values are read from environment variables (or a
local `.env` file during development) so the same code can move from
local dev to staging to production without code changes.
"""

from functools import lru_cache
from pathlib import Path
from typing import ClassVar, List, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application settings, populated from the environment."""

    env_file_path: ClassVar[Path] = Path(__file__).resolve().parent.parent.parent / ".env"

    model_config = SettingsConfigDict(
        env_file=str(env_file_path),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- App metadata ---
    APP_NAME: str = "PromptShield API"
    APP_VERSION: str = "0.1.0"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = False

    @field_validator("DEBUG", mode="before")
    @classmethod
    def parse_debug(cls, value):
        if isinstance(value, bool):
            return value
        if value is None:
            return False
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"1", "true", "t", "yes", "y", "on"}:
                return True
            if normalized in {"0", "false", "f", "no", "n", "off"}:
                return False
            return False
        return bool(value)

    # --- API ---
    API_V1_PREFIX: str = "/api/v1"

    # --- CORS ---
    # Comma-separated list of allowed origins, e.g.
    # "http://localhost:5173,http://127.0.0.1:5173". Stored as a raw
    # string (not List[...]) so pydantic-settings doesn't attempt to
    # JSON-decode it; `cors_origins` below parses it safely.
    # Wildcard "*" is intentionally never used, even in development,
    # so this config is safe to promote to production as-is.
    BACKEND_CORS_ORIGINS: str = ""

    @property
    def cors_origins(self) -> List[str]:
        return [origin.strip() for origin in self.BACKEND_CORS_ORIGINS.split(",") if origin.strip()]

    # --- Logging ---
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # --- Database ---
    # SQLite by default -- zero external setup. Point this at PostgreSQL
    # in staging/production without changing any code, e.g.:
    #   postgresql+psycopg2://user:password@host:5432/promptshield
    # Every service talks to the database exclusively through
    # SQLAlchemy's Session (see `app/db/base.py`), so the swap is a
    # one-line env var change.
    DATABASE_URL: str = "sqlite:///./promptshield.db"
# --- Auth ---
    JWT_SECRET_KEY: str = "change-this-secret-in-your-.env-file"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    # --- Execution Engine (BrowserService) ---
    EXECUTION_HEADLESS: bool = False
    EXECUTION_TIMEOUT_SECONDS: float = 20.0


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.

    Using lru_cache means the environment is only read/parsed once per
    process, while still allowing tests to override via
    `get_settings.cache_clear()` + monkeypatched env vars.
    """
    return Settings()