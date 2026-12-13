"""Tests for the transparent rule-based scam message analyzer."""

from app.core.config import get_settings


def test_high_risk_scam_message(client):
    payload = {
        "text": (
            "URGENT: Dear customer, your SBI bank account KYC has expired and will be blocked "
            "within 2 hours. Share your OTP immediately or install AnyDesk to verify."
        )
    }
    response = client.post("/api/analyze/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["analysis_type"] == "message"
    assert data["risk_level"] == "high"
    assert data["score_type"] == "heuristic"
    assert isinstance(data["risk_score"], int)
    assert data["risk_score"] >= 55

    codes = {ind["code"] for ind in data["indicators"]}
    assert "credential_or_remote_access_request" in codes
    assert "account_threat_or_suspension" in codes
    assert "urgency_pressure" in codes
    assert len(data["recommendations"]) > 0
    assert len(data["limitations"]) > 0


def test_benign_message_returns_low_risk_with_caveat(client):
    payload = {
        "text": "Hi team, our project sync meeting is scheduled for 3 PM tomorrow in Conference Room B."
    }
    response = client.post("/api/analyze/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] == "low"
    assert data["risk_score"] == 0
    assert data["indicators"] == []
    assert "does not guarantee" in data["summary"].lower()


def test_single_keyword_does_not_force_high_risk(client):
    payload = {"text": "Please reply urgently with the updated presentation slides."}
    response = client.post("/api/analyze/message", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] in {"low", "medium"}
    assert data["risk_level"] != "high"


def test_empty_and_whitespace_message_rejected(client):
    for text in ("", "   \n\t  "):
        response = client.post("/api/analyze/message", json={"text": text})
        assert response.status_code == 422
        data = response.json()
        assert data["status"] == "error"
        assert data["code"] == "INVALID_INPUT"


def test_oversized_message_rejected(client):
    max_len = get_settings().max_text_length
    response = client.post("/api/analyze/message", json={"text": "a" * (max_len + 1)})
    assert response.status_code == 413
    data = response.json()
    assert data["status"] == "error"
    assert data["code"] == "INPUT_TOO_LONG"
