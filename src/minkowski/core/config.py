"""Application settings loaded from environment / .env."""

from functools import lru_cache
from uuid import UUID

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://minkowski:minkowski@localhost:5432/minkowski"
    )

    # Object storage
    s3_endpoint_url: str = Field(default="http://localhost:9000")
    s3_region: str = Field(default="us-east-1")
    s3_access_key: str = Field(default="minioadmin")
    s3_secret_key: str = Field(default="minioadmin")
    s3_bucket: str = Field(default="minkowski-videos")
    s3_presigned_url_expires_seconds: int = Field(default=3600, ge=60, le=7 * 24 * 3600)

    # Upload limits
    max_file_size_bytes: int = Field(default=5 * 1024 * 1024 * 1024, gt=0)  # 5 GiB
    max_files_per_batch: int = Field(default=200, gt=0)
    allowed_mime_types: list[str] = Field(
        default_factory=lambda: [
            "video/mp4",
            "video/quicktime",
            "video/x-matroska",
            "video/webm",
        ]
    )

    # API
    api_v1_prefix: str = Field(default="/api/v1")
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000", "http://localhost:5173"]
    )

    # Stub auth (Phase 0)
    default_workspace_id: UUID = Field(default=UUID("00000000-0000-0000-0000-000000000001"))

    # Logging
    log_level: str = Field(default="INFO")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings instance. Use as a FastAPI dependency."""
    return Settings()
