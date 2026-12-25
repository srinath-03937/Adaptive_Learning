"""Centralized application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import List

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed environment settings for the FastAPI application and workers."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "Adaptive Learning and Intelligent Education Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    DEMO_MODE: bool = True
    API_PREFIX: str = "/api"
    FRONTEND_URL: str = "http://localhost:5173"
    CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )

    # Security / JWT
    JWT_SECRET_KEY: str = "dev-only-insecure-secret-change-in-production-min-32-chars"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # Database
    DATABASE_URL: str = "sqlite:///./alep_dev.db"

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_ALWAYS_EAGER: bool = True

    # External APIs (backend-only; never sent to frontend)
    YOUTUBE_API_KEY: str = ""
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GROQ_API_KEY: str = ""
    GROQ_LLM_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_WHISPER_MODEL: str = "whisper-large-v3-turbo"

    # Transcription & Notes
    TRANSCRIPTION_TEMP_DIR: str = "./tmp/audio"
    WHISPER_MAX_FILE_MB: int = 20
    WHISPER_CHUNK_MINUTES: int = 35
    NOTES_CHUNK_MINUTES: int = 40
    NOTES_MAX_CHUNK_TOKENS: int = 7000
    NOTES_CHUNK_OVERLAP_SEGMENTS: int = 4

    # RAG & Embeddings
    EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    RAG_TOP_K: int = 5
    RAG_SIMILARITY_THRESHOLD: float = 0.25
    RAG_UPLOAD_DIR: str = "./tmp/rag_documents"
    MAX_UPLOAD_SIZE_MB: int = 25

    # ML
    ML_ARTIFACTS_DIR: str = "./app/ml/artifacts"
    ML_DATA_DIR: str = "../ml_data"

    # Rate Limiting
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120

    @model_validator(mode="after")
    def _normalize_database_url(self) -> "Settings":
        """Normalize Supabase/Render PostgreSQL URIs to use the installed psycopg v3 driver."""
        if self.DATABASE_URL.startswith("postgres://"):
            self.DATABASE_URL = "postgresql+psycopg://" + self.DATABASE_URL[len("postgres://"):]
        elif self.DATABASE_URL.startswith("postgresql://"):
            self.DATABASE_URL = "postgresql+psycopg://" + self.DATABASE_URL[len("postgresql://"):]
        return self

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def youtube_configured(self) -> bool:
        return bool(self.YOUTUBE_API_KEY and not self.YOUTUBE_API_KEY.startswith("your-"))

    @property
    def groq_configured(self) -> bool:
        return bool(self.GROQ_API_KEY and not self.GROQ_API_KEY.startswith("your-"))

    @property
    def gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY and not self.GEMINI_API_KEY.startswith("your-"))


@lru_cache
def get_settings() -> Settings:
    """Return cached settings singleton."""
    return Settings()
