"""Health check endpoint reporting service readiness and enabled capabilities."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.services.media_analyzer import get_media_capabilities
from app.services.ocr_service import get_ocr_capabilities

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Return service health and feature availability without leaking secrets."""
    ocr_info = get_ocr_capabilities(settings)
    media_info = get_media_capabilities(settings)
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "environment": settings.app_env,
        "limits": {
            "max_text_length": settings.max_text_length,
            "max_url_length": settings.max_url_length,
            "max_upload_mb": settings.max_upload_mb,
            "max_media_image_mb": settings.max_media_image_mb,
            "max_media_video_mb": settings.max_media_video_mb,
            "max_video_frames": settings.max_video_frames,
        },
        "capabilities": {
            "message_analysis": True,
            "url_analysis": True,
            "payment_screenshot_ocr": ocr_info["available"],
            "ocr_engine": ocr_info["engine"],
            "media_analysis": media_info["available"],
            "media_model": media_info["model_id"],
            "media_license": media_info["license"],
        },
    }
