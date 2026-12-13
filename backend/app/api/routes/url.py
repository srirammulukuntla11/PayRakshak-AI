"""Route for safe structural URL analysis (never visits or fetches URLs)."""

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings, get_settings
from app.core.rate_limit import get_rate_limit_string, limiter
from app.schemas.analysis import AnalysisResponse, ErrorResponse, UrlAnalyzeRequest
from app.services.url_analyzer import UrlValidationError, analyze_url

router = APIRouter(tags=["analysis"])


@router.post(
    "/api/analyze/url",
    response_model=AnalysisResponse,
    responses={
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
@limiter.limit(get_rate_limit_string)
def analyze_url_route(
    request: Request,
    payload: UrlAnalyzeRequest,
    settings: Settings = Depends(get_settings),
):
    """Inspect structural URL signals safely without making outbound requests."""
    try:
        return analyze_url(payload.url, max_length=settings.max_url_length)
    except UrlValidationError as exc:
        status_code = 413 if exc.code == "INPUT_TOO_LONG" else 422
        return JSONResponse(
            status_code=status_code,
            content=ErrorResponse(
                code=exc.code,
                message=exc.message,
            ).model_dump(),
        )
