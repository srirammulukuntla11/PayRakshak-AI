"""Application configuration loaded from environment variables."""

from functools import lru_cache
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings with safe defaults."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    app_name: str = Field(default="PayRakshak AI", alias="APP_NAME")
    app_version: str = "1.0.0"

    # Comma-separated list of allowed frontend origins for CORS
    frontend_origin: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="FRONTEND_ORIGIN",
    )

    max_text_length: int = Field(default=10000, ge=100, le=50000, alias="MAX_TEXT_LENGTH")
    max_url_length: int = Field(default=2048, ge=128, le=8192, alias="MAX_URL_LENGTH")
    max_upload_mb: int = Field(default=5, ge=1, le=20, alias="MAX_UPLOAD_MB")
    rate_limit_per_minute: int = Field(default=60, ge=5, le=1000, alias="RATE_LIMIT_PER_MINUTE")

    ocr_engine: str = Field(default="auto", alias="OCR_ENGINE")
    tesseract_cmd: str = Field(default="", alias="TESSERACT_CMD")

    # Media / deepfake analysis settings
    media_model_enabled: bool = Field(default=True, alias="MEDIA_MODEL_ENABLED")
    media_model_dir: str = Field(
        default=".model_cache/community_forensics_vit",
        alias="MEDIA_MODEL_DIR",
    )
    media_model_auto_download: bool = Field(default=True, alias="MEDIA_MODEL_AUTO_DOWNLOAD")
    max_media_image_mb: int = Field(default=10, ge=1, le=25, alias="MAX_MEDIA_IMAGE_MB")
    max_media_video_mb: int = Field(default=25, ge=1, le=100, alias="MAX_MEDIA_VIDEO_MB")
    max_video_frames: int = Field(default=8, ge=1, le=24, alias="MAX_VIDEO_FRAMES")

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def max_media_image_bytes(self) -> int:
        return self.max_media_image_mb * 1024 * 1024

    @property
    def max_media_video_bytes(self) -> int:
        return self.max_media_video_mb * 1024 * 1024

    @property
    def allowed_origins(self) -> List[str]:
        origins = [o.strip().rstrip("/") for o in self.frontend_origin.split(",") if o.strip()]
        return origins or ["http://localhost:5173"]


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
