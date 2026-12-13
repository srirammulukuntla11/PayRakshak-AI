"""Tests for the offline structural URL analyzer."""

import socket
import urllib.request

from app.core.config import get_settings


def test_normal_https_url_returns_low_with_no_safety_guarantee(client):
    response = client.post(
        "/api/analyze/url",
        json={"url": "https://www.npci.org.in/what-we-do/upi/product-overview"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "completed"
    assert data["analysis_type"] == "url"
    assert data["risk_level"] == "low"
    assert data["score_type"] == "heuristic"
    assert "does not mean the website is safe" in data["summary"].lower()
    assert data["metadata"]["fetched_remotely"] is False


def test_suspicious_url_with_ip_userinfo_and_port(client):
    response = client.post(
        "/api/analyze/url",
        json={"url": "http://trusted-bank.com@192.168.1.50:8443/login"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] == "high"
    codes = {ind["code"] for ind in data["indicators"]}
    assert "insecure_http_scheme" in codes
    assert "user_info_present" in codes
    assert "ip_address_host" in codes
    assert "unusual_port" in codes


def test_punycode_and_shortener_urls(client):
    puny_resp = client.post(
        "/api/analyze/url",
        json={"url": "https://xn--pple-43d.com/verify"},
    )
    assert puny_resp.status_code == 200
    puny_codes = {i["code"] for i in puny_resp.json()["indicators"]}
    assert "punycode_idn_host" in puny_codes

    short_resp = client.post(
        "/api/analyze/url",
        json={"url": "https://bit.ly/3example"},
    )
    assert short_resp.status_code == 200
    short_codes = {i["code"] for i in short_resp.json()["indicators"]}
    assert "url_shortener_domain" in short_codes


def test_very_long_url_flagged(client):
    long_url = "https://example.com/verify?" + ("param=value&" * 20)
    response = client.post("/api/analyze/url", json={"url": long_url})
    assert response.status_code == 200
    codes = {i["code"] for i in response.json()["indicators"]}
    assert "excessive_url_length" in codes


def test_non_http_and_malformed_urls_rejected(client):
    for bad_url in (
        "",
        "javascript:alert(1)",
        "ftp://files.example.com/archive.zip",
        "example.com/login",
        "https://",
        "https://bad..domain.com/path",
        "https://example.com/with space",
    ):
        resp = client.post("/api/analyze/url", json={"url": bad_url})
        assert resp.status_code == 422
        assert resp.json()["status"] == "error"


def test_oversized_url_rejected(client):
    max_len = get_settings().max_url_length
    resp = client.post("/api/analyze/url", json={"url": "https://example.com/" + ("a" * max_len)})
    assert resp.status_code == 413
    assert resp.json()["code"] == "INPUT_TOO_LONG"


def test_url_analyzer_never_makes_network_calls(client, monkeypatch):
    def fail_network(*args, **kwargs):
        raise AssertionError("URL analyzer must never perform network or DNS calls!")

    monkeypatch.setattr(socket, "create_connection", fail_network)
    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    monkeypatch.setattr(urllib.request, "urlopen", fail_network)

    resp = client.post("/api/analyze/url", json={"url": "https://example.com/account"})
    assert resp.status_code == 200
