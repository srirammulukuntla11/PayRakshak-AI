"""Route for deepfake / synthetic image & video analysis."""

from fastapi import APIRouter, Depends, File, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.rate_limit import get_rate_limit_string, limiter
from app.schemas.analysis import AnalysisResponse, ErrorResponse
from app.services.media_analyzer import analyze_media_upload
from app.utils.cleanup import safe_remove_file
from app.utils.file_validation import FileValidationError, validate_and_save_media

router = APIRouter(tags=["analysis"])


@router.post(
    "/api/analyze/media",
    response_model=AnalysisResponse,
    responses={
        413: {"model": ErrorResponse},
        415: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        503: {"model": AnalysisResponse},
    },
)
@limiter.limit(get_rate_limit_string)
async def analyze_media_route(
    request: Request,
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
):
    """Validate an uploaded image or video, run ONNX deepfake analysis, and clean up temp files."""
    validated_upload = None
    try:
        validated_upload = await validate_and_save_media(
            upload=file,
            max_image_bytes=settings.max_media_image_bytes,
            max_video_bytes=settings.max_media_video_bytes,
        )
        result = analyze_media_upload(validated_upload, settings)
        if result.status == "unavailable":
            return JSONResponse(status_code=503, content=result.model_dump())
        return result
    except FileValidationError as exc:
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        )
    finally:
        if validated_upload is not None:
            safe_remove_file(validated_upload.temp_path)
        await file.close()
