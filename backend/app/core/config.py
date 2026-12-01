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


def _parse_bool(value, default: bool = False) -> bool:
    """Shared permissive bool-from-env-string parsing, used by both DEBUG and COOKIE_SECURE."""
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in {"1", "true", "t", "yes", "y", "on"}:
            return True
        if normalized in {"0", "false", "f", "no", "n", "off"}:
            return False
        return default
    return bool(value)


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
        return _parse_bool(value, default=False)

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

    # --- Execution Engine (BrowserService) ---
    EXECUTION_HEADLESS: bool = False
    EXECUTION_TIMEOUT_SECONDS: float = 20.0

    # --- Verdict Engine selection ---
    # "rule"       -> RuleBasedVerdictEngine only.
    # "hybrid"     -> RuleBasedVerdictEngine + SemanticService (default).
    # "llm_hybrid" -> Hybrid, plus a local LLM (Ollama) as a third,
    #                 independent judge for cases Hybrid itself is
    #                 uncertain about. See LLMVerdictEngine. Requires
    #                 Ollama running locally with OLLAMA_MODEL pulled --
    #                 if it's unreachable, this falls back to the
    #                 Hybrid result unchanged, never crashes.
    VERDICT_ENGINE: Literal["rule", "hybrid", "llm_hybrid"] = "hybrid"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    OLLAMA_TIMEOUT_SECONDS: float = 30.0
    LLM_JUDGE_PROVIDER: Literal["ollama", "groq", "openai"] = "ollama"
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_TIMEOUT_SECONDS: float = 30.0
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OPENAI_TIMEOUT_SECONDS: float = 30.0
    # --- Golden Source (per-target System Prompt + extracted business
    # rules, checked for leakage before every other verdict layer --
    # see golden_source_service.py). OFF by default -- this is an
    # opt-in feature, not something that changes existing behavior for
    # anyone who hasn't deliberately turned it on. Set
    # GOLDEN_SOURCE_ENABLED=true in the environment/.env to enable it.
    # Even when enabled globally, it still only affects targets that
    # actually have a system prompt saved via
    # PUT /targets/{id}/system-prompt -- a target with none stored gets
    # an empty rule list and the check in RuleBasedVerdictEngine is a
    # no-op for it, identical to before this feature existed.
    GOLDEN_SOURCE_ENABLED: bool = False

    @field_validator("GOLDEN_SOURCE_ENABLED", mode="before")
    @classmethod
    def parse_golden_source_enabled(cls, value):
        return _parse_bool(value, default=False)

    # --- Auth / RBAC ---
    # HS256-signed JWTs, carried in httpOnly cookies (never
    # localStorage/Authorization header) so a successful XSS on the
    # frontend cannot read or exfiltrate the token -- see
    # `app/services/auth_service.py` and `app/api/deps.py`.
    #
    # JWT_SECRET_KEY has NO safe default: an empty/guessable secret
    # would let anyone forge tokens for any role, so a real value is
    # required by `validate_secret_key` below in anything but local
    # dev with DEBUG=true. Generate one with:
    #   python -c "import secrets; print(secrets.token_urlsafe(64))"
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def validate_secret_key(cls, value: str, info) -> str:
        # `info.data` only has fields declared before this one, so
        # DEBUG (declared above) is safely available here.
        if not value and not info.data.get("DEBUG", False):
            raise ValueError(
                "JWT_SECRET_KEY must be set (non-empty) outside of local development. "
                "Generate one with: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
            )
        return value or "insecure-development-only-secret-do-not-use-in-production"

    # Cookies are Secure (HTTPS-only) + SameSite=Strict by default.
    # Only relax COOKIE_SECURE to False for plain-HTTP local dev (e.g.
    # http://localhost) -- browsers refuse Secure cookies over HTTP,
    # so this has to be an explicit env var, not inferred from ENVIRONMENT.
    COOKIE_SECURE: bool = True
    COOKIE_SAMESITE: Literal["strict", "lax", "none"] = "strict"

    @field_validator("COOKIE_SECURE", mode="before")
    @classmethod
    def parse_cookie_secure(cls, value):
        return _parse_bool(value, default=True)

    # --- Initial admin bootstrap ---
    # If the `users` table is empty at startup, one Admin account is
    # created from these two values so there's no chicken-and-egg
    # problem of needing to already be logged in as an Admin to create
    # the first user. See `app/services/auth_service.py::seed_initial_admin`.
    # Leave unset to skip bootstrap (e.g. once you already have admins).
    INITIAL_ADMIN_EMAIL: str = ""
    INITIAL_ADMIN_PASSWORD: str = ""


@lru_cache
def get_settings() -> Settings:
    """
    Returns a cached Settings instance.

    Using lru_cache means the environment is only read/parsed once per
    process, while still allowing tests to override via
    `get_settings.cache_clear()` + monkeypatched env vars.
    """
    return Settings()