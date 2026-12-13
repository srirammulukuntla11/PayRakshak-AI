"""Shared pytest fixtures for PayRakshak AI backend tests."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/ is importable when running pytest from project root or backend/
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.rate_limit import limiter  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Reset in-memory slowapi counters before each test."""
    limiter.reset()
    yield


@pytest.fixture
def client():
    """FastAPI TestClient with configured test origin."""
    with TestClient(app) as test_client:
        yield test_client
