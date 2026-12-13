"""FastAPI application entrypoint for PayRakshak AI."""

from __future__ import annotations

import logging
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.api.routes.health import router as health_router
from app.api.routes.media import router as media_router
from app.api.routes.message import router as message_router
from app.api.routes.payment_screenshot import router as payment_screenshot_router
from app.api.routes.url import router as url_router
from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.schemas.analysis import ErrorResponse

# Configure privacy-safe logging (never logs request bodies, URLs, or uploaded files)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("payrakshak.api")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Explainable digital-fraud risk assessment API.",
        docs_url="/docs" if settings.app_env != "production" else None,
        redoc_url="/redoc" if settings.app_env != "production" else None,
    )

    app.state.limiter = limiter

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.middleware("http")
    async def privacy_safe_request_logger(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = round((time.perf_counter() - start) * 1000, 1)
        # Only log method, route path, status, and timing—never payloads or query parameters
        logger.info(
            "method=%s path=%s status=%s duration_ms=%s",
            request.method,
            request.url.path,
            response.status_code,
            elapsed_ms,
        )
        return response

    @app.exception_handler(RateLimitExceeded)
    async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
        return JSONResponse(
            status_code=429,
            content=ErrorResponse(
                code="RATE_LIMITED",
                message="Too many analysis requests. Please wait a moment before trying again.",
            ).model_dump(),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        details = []
        for err in exc.errors()[:5]:
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid value")
            details.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse(
            status_code=422,
            content=ErrorResponse(
                code="VALIDATION_ERROR",
                message="Please check the submitted input and try again.",
                details=details or None,
            ).model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content=ErrorResponse(
                code="HTTP_ERROR",
                message=str(exc.detail) if exc.detail else "Request failed.",
            ).model_dump(),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error("Unhandled error on path=%s error_type=%s", request.url.path, type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=ErrorResponse(
                code="INTERNAL_ERROR",
                message="An unexpected error occurred while processing your request.",
            ).model_dump(),
        )

    app.include_router(health_router)
    app.include_router(message_router)
    app.include_router(url_router)
    app.include_router(payment_screenshot_router)
    app.include_router(media_router)

    return app


app = create_app()
