"""Security, privacy-safe logging, and rate-limiting tests."""

import logging


def test_raw_user_inputs_not_logged(client, caplog):
    secret_message = "SECRET_OTP_998877_DO_NOT_LOG"
    secret_url = "https://example.com/reset?token=TOP_SECRET_TOKEN_XYZ"

    with caplog.at_level(logging.INFO, logger="payrakshak.api"):
        r1 = client.post("/api/analyze/message", json={"text": secret_message})
        r2 = client.post("/api/analyze/url", json={"url": secret_url})

    assert r1.status_code == 200
    assert r2.status_code == 200

    combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert secret_message not in combined_logs
    assert "TOP_SECRET_TOKEN_XYZ" not in combined_logs
    assert "/api/analyze/message" in combined_logs
    assert "/api/analyze/url" in combined_logs


def test_rate_limit_enforced_with_structured_error(client):
    # Default configured limit is 60/minute; verify 61st request returns HTTP 429 ErrorResponse
    statuses = []
    for _ in range(62):
        resp = client.post("/api/analyze/url", json={"url": "https://example.com"})
        statuses.append(resp.status_code)
        if resp.status_code == 429:
            body = resp.json()
            assert body["status"] == "error"
            assert body["code"] == "RATE_LIMITED"
            break
    assert 429 in statuses
