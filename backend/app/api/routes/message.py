"""Route for suspicious message analysis."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.rate_limit import get_rate_limit_string, limiter
from app.schemas.analysis import AnalysisResponse, ErrorResponse, MessageAnalyzeRequest
from app.services.message_analyzer import analyze_message

router = APIRouter(tags=["analysis"])


@router.post(
    "/api/analyze/message",
    response_model=AnalysisResponse,
    responses={
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
@limiter.limit(get_rate_limit_string)
def analyze_message_route(
    request: Request,
    payload: MessageAnalyzeRequest,
    settings: Settings = Depends(get_settings),
):
    """Analyze suspicious plain-text message content using transparent rules."""
    cleaned = payload.text.strip()
    if not cleaned:
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="INVALID_INPUT",
                message="Please enter a message to analyze.",
            ).model_dump(),
        )

    if len(cleaned) > settings.max_text_length:
        return JSONResponse(
            status_code=413,
            content=ErrorResponse(
                code="INPUT_TOO_LONG",
                message=f"Message exceeds the maximum allowed length of {settings.max_text_length} characters.",
            ).model_dump(),
        )

    return analyze_message(cleaned)
