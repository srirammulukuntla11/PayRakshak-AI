"""Route for payment screenshot upload, validation, OCR, and cleanup."""

import math
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.rate_limit import get_rate_limit_string, limiter
from app.schemas.analysis import AnalysisResponse, ErrorResponse
from app.services.ocr_service import extract_text_from_image, get_ocr_capabilities
from app.services.payment_analyzer import analyze_payment_screenshot, build_ocr_unavailable_response
from app.utils.cleanup import safe_remove_file
from app.utils.file_validation import FileValidationError, validate_and_save_image

router = APIRouter(tags=["analysis"])


def _parse_expected_amount(raw_amount: Optional[str]) -> Optional[float]:
    if raw_amount is None:
        return None
    cleaned = raw_amount.strip().replace(",", "")
    if not cleaned:
        return None
    try:
        val = float(cleaned)
    except ValueError as exc:
        raise ValueError("Expected amount must be a valid positive number.") from exc
    if not math.isfinite(val) or val <= 0 or val > 10_000_000:
        raise ValueError("Expected amount must be greater than 0 and at most 10,000,000.")
    return round(val, 2)


@router.post(
    "/api/analyze/payment-screenshot",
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
async def analyze_payment_screenshot_route(
    request: Request,
    file: UploadFile = File(...),
    expected_amount: Optional[str] = Form(default=None),
    settings: Settings = Depends(get_settings),
):
    """Validate an uploaded screenshot, run OCR, and return heuristic payment checks."""
    try:
        parsed_expected_amount = _parse_expected_amount(expected_amount)
    except ValueError as exc:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="INVALID_EXPECTED_AMOUNT",
                message=str(exc),
            ).model_dump(),
        )

    validated_upload = None
    try:
        validated_upload = await validate_and_save_image(
            upload=file,
            max_upload_bytes=settings.max_upload_bytes,
        )

        # Check OCR capability after validating file so invalid uploads still get accurate 4xx errors
        ocr_caps = get_ocr_capabilities(settings)
        if not ocr_caps["available"]:
            unavailable_resp = build_ocr_unavailable_response(
                ocr_caps["reason"] or "No OCR engine is available."
            )
            return JSONResponse(status_code=503, content=unavailable_resp.model_dump())

        ocr_result = extract_text_from_image(validated_upload.temp_path, settings)
        image_info = {
            "detected_mime": validated_upload.detected_mime,
            "image_dimensions": f"{validated_upload.width}x{validated_upload.height}",
            "byte_size": validated_upload.byte_size,
        }
        result = analyze_payment_screenshot(
            ocr_result=ocr_result,
            expected_amount=parsed_expected_amount,
            image_info=image_info,
        )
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
