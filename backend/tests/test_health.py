"""Tests for /api/health, CORS headers, and consistent error envelope."""


def test_health_endpoint(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["service"] == "PayRakshak AI"
    assert data["capabilities"]["message_analysis"] is True
    assert data["capabilities"]["url_analysis"] is True
    assert isinstance(data["capabilities"]["media_analysis"], bool)
    assert data["capabilities"]["media_model"] == "buildborderless/CommunityForensics-DeepfakeDet-ViT"
    assert data["capabilities"]["media_license"] == "MIT"
    assert "max_text_length" in data["limits"]
    assert "max_upload_mb" in data["limits"]
    assert "max_media_video_mb" in data["limits"]


def test_cors_allows_configured_origin_and_blocks_unknown(client):
    allowed = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"

    disallowed = client.options(
        "/api/health",
        headers={
            "Origin": "https://untrusted-origin.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert disallowed.headers.get("access-control-allow-origin") is None


def test_invalid_json_returns_consistent_error_envelope(client):
    response = client.post("/api/analyze/message", json={})
    assert response.status_code == 422
    data = response.json()
    assert data["status"] == "error"
    assert data["code"] == "VALIDATION_ERROR"
    assert "message" in data
