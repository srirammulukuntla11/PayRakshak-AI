"""Rate limiter configuration for API protection."""

from slowapi import Limiter
from slowapi.util import get_remote_address

from app.core.config import get_settings

limiter = Limiter(key_func=get_remote_address)


def get_rate_limit_string() -> str:
    """Return configured per-minute rate limit rule."""
    settings = get_settings()
    return f"{settings.rate_limit_per_minute}/minute"
