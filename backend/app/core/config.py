"""
Central application configuration.
All values are overridable via environment variables / .env file so the
same codebase runs unchanged in dev, CI, and production (Render/Railway/EC2).
"""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # --- General ---
    APP_NAME: str = "AI Interview Assistant"
    ENV: Literal["development", "production", "test"] = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"

    # --- Security ---
    SECRET_KEY: str = "change-this-in-production-please"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24h
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # --- Database ---
    # Defaults to local SQLite for zero-config local dev; set DATABASE_URL to a
    # postgres:// DSN in production (Render/Railway provide this automatically).
    DATABASE_URL: str = "sqlite:///./interview_assistant.db"

    # --- CORS ---
    CORS_ORIGINS: list[str] = ["http://localhost:3000"]

    # --- AI Providers (pluggable — set which one is active) ---
    AI_PROVIDER: Literal["gemini", "claude"] = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash-lite"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-4-6"

    # --- Speech-to-text ---
    WHISPER_MODEL_SIZE: Literal["tiny", "base", "small", "medium", "large"] = "base"

    # --- File uploads ---
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_MB: int = 15

    # --- Embeddings (resume <-> JD matching) ---
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"


@lru_cache
def get_settings() -> Settings:
    return Settings()
