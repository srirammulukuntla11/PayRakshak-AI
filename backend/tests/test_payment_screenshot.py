"""Tests for payment screenshot upload, OCR analysis, error paths, and cleanup."""

import io
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from app.services.ocr_service import OcrExtractionResult
from app.services.payment_analyzer import MANDATORY_PAYMENT_WARNING


def _create_receipt_image_bytes(lines: list[str]) -> bytes:
    img = Image.new("RGB", (720, 360), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    y = 30
    for line in lines:
        draw.text((30, y), line, fill=(15, 23, 42))
        y += 45
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_payment_screenshot_ocr_success_and_cleanup(client, monkeypatch):
    temp_upload_dir = Path(tempfile.gettempdir()) / "payrakshak_uploads"
    before_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()

    # Use deterministic OCR output via monkeypatch on the route's OCR wrapper while also testing real validation & cleanup
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.get_ocr_capabilities",
        lambda settings: {"available": True, "engine": "rapidocr-onnxruntime", "reason": None},
    )
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.extract_text_from_image",
        lambda path, settings: OcrExtractionResult(
            available=True,
            engine="rapidocr-onnxruntime",
            text="Payment Successful\nRs. 1500.00\nUTR: 412345678901\n12/12/2026 10:15 AM\nmerchant@okaxis",
        ),
    )

    img_bytes = _create_receipt_image_bytes(["Payment Successful", "Rs. 1500.00", "UTR: 412345678901"])
    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
        data={"expected_amount": "1500"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["analysis_type"] == "payment_screenshot"
    assert data["risk_level"] == "low"
    assert MANDATORY_PAYMENT_WARNING in data["recommendations"]
    assert data["metadata"]["extracted_fields"]["detected_amounts"] == [1500.0]
    assert data["metadata"]["extracted_fields"]["transaction_reference"] == "412345678901"

    after_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()
    assert after_files == before_files


def test_payment_screenshot_amount_mismatch_and_pending_status(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.get_ocr_capabilities",
        lambda settings: {"available": True, "engine": "tesseract", "reason": None},
    )
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.extract_text_from_image",
        lambda path, settings: OcrExtractionResult(
            available=True,
            engine="tesseract",
            text="Payment Pending\nRs. 500.00\nRef: ABC12345",
        ),
    )

    img_bytes = _create_receipt_image_bytes(["Payment Pending", "Rs. 500.00"])
    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
        data={"expected_amount": "1500"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] == "high"
    codes = {i["code"] for i in data["indicators"]}
    assert "non_completed_status" in codes
    assert "expected_amount_mismatch" in codes


def test_payment_screenshot_ocr_unavailable_returns_503_and_cleans_up(client, monkeypatch):
    temp_upload_dir = Path(tempfile.gettempdir()) / "payrakshak_uploads"
    before_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()

    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.get_ocr_capabilities",
        lambda settings: {"available": False, "engine": None, "reason": "OCR disabled for test."},
    )

    img_bytes = _create_receipt_image_bytes(["Paid Rs. 100"])
    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
    )
    assert resp.status_code == 503
    data = resp.json()
    assert data["status"] == "unavailable"
    assert data["risk_level"] == "unable_to_assess"
    assert MANDATORY_PAYMENT_WARNING in data["recommendations"]

    after_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()
    assert after_files == before_files


def test_payment_screenshot_ocr_failure_returns_unable_to_assess_and_cleans_up(client, monkeypatch):
    temp_upload_dir = Path(tempfile.gettempdir()) / "payrakshak_uploads"
    before_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()

    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.get_ocr_capabilities",
        lambda settings: {"available": True, "engine": "tesseract", "reason": None},
    )
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.extract_text_from_image",
        lambda path, settings: OcrExtractionResult(
            available=True,
            engine="tesseract",
            error="Simulated OCR processing failure.",
        ),
    )

    img_bytes = _create_receipt_image_bytes(["Paid Rs. 100"])
    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "error"
    assert data["risk_level"] == "unable_to_assess"

    after_files = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()
    assert after_files == before_files


def test_payment_screenshot_invalid_uploads_and_expected_amount(client):
    # Invalid expected amount
    img_bytes = _create_receipt_image_bytes(["Paid Rs. 100"])
    bad_amt = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
        data={"expected_amount": "-50"},
    )
    assert bad_amt.status_code == 422
    assert bad_amt.json()["code"] == "INVALID_EXPECTED_AMOUNT"

    # Disguised non-image file
    fake_img = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("script.png", b"not-a-real-image", "image/png")},
    )
    assert fake_img.status_code == 415
    assert fake_img.json()["code"] == "UNSUPPORTED_FILE_TYPE"


def test_payment_screenshot_comma_amounts_and_word_boundary(client, monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.get_ocr_capabilities",
        lambda settings: {"available": True, "engine": "rapidocr-onnxruntime", "reason": None},
    )
    monkeypatch.setattr(
        "app.api.routes.payment_screenshot.extract_text_from_image",
        lambda path, settings: OcrExtractionResult(
            available=True,
            engine="rapidocr-onnxruntime",
            text="Paid ₹25,000.50\nSpecial offers 999\nUTR: 998877665544\n12/12/2026 09:00 AM",
        ),
    )

    img_bytes = _create_receipt_image_bytes(["Paid Rs 25,000.50"])
    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("receipt.png", img_bytes, "image/png")},
        data={"expected_amount": "25000.50"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] == "low"
    assert data["metadata"]["extracted_fields"]["detected_amounts"] == [25000.5]


def test_payment_screenshot_real_ocr_engine_end_to_end(client):
    from PIL import ImageFont
    from app.core.config import get_settings
    from app.services.ocr_service import get_ocr_capabilities

    caps = get_ocr_capabilities(get_settings())
    assert caps["available"] is True

    img = Image.new("RGB", (800, 420), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=28)
    lines = [
        "Payment Successful",
        "INR 1250.00",
        "UTR 412345678901",
        "12/12/2026 11:30 AM",
    ]
    y = 40
    for line in lines:
        draw.text((40, y), line, fill=(0, 0, 0), font=font)
        y += 75
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    resp = client.post(
        "/api/analyze/payment-screenshot",
        files={"file": ("live_ocr_receipt.png", buf.getvalue(), "image/png")},
        data={"expected_amount": "1250"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["metadata"]["ocr_engine"] in {"rapidocr", "rapidocr-onnxruntime", "tesseract"}
    assert "1250" in data["metadata"]["extracted_text"]
    assert data["metadata"]["extracted_fields"]["detected_amounts"] == [1250.0]
    assert data["risk_level"] == "low"
