"""Unit tests for file validation magic bytes, PIL verification, and temp cleanup."""

import io
from pathlib import Path

import pytest
from fastapi import UploadFile
from PIL import Image

from app.utils.cleanup import safe_remove_file
from app.utils.file_validation import FileValidationError, validate_and_save_image


def _make_png_bytes(width=120, height=80) -> bytes:
    buf = io.BytesIO()
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.mark.anyio
async def test_valid_png_upload_saves_with_generated_name_and_cleans_up(tmp_path):
    raw = _make_png_bytes()
    upload = UploadFile(filename="../../evil_name.png", file=io.BytesIO(raw))

    validated = await validate_and_save_image(upload, max_upload_bytes=1024 * 1024, temp_dir=tmp_path)
    try:
        assert validated.detected_format == "PNG"
        assert validated.detected_mime == "image/png"
        assert validated.width == 120
        assert validated.height == 80
        assert validated.temp_path.parent == tmp_path
        assert "evil_name" not in validated.temp_path.name
        assert validated.temp_path.exists()
    finally:
        assert safe_remove_file(validated.temp_path) is True
        assert not validated.temp_path.exists()


@pytest.mark.anyio
async def test_disguised_text_file_with_png_extension_rejected(tmp_path):
    upload = UploadFile(filename="fake.png", file=io.BytesIO(b"<html>not an image</html>"))
    with pytest.raises(FileValidationError) as exc:
        await validate_and_save_image(upload, max_upload_bytes=1024 * 1024, temp_dir=tmp_path)
    assert exc.value.code == "UNSUPPORTED_FILE_TYPE"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_corrupted_png_header_rejected(tmp_path):
    corrupted = b"\x89PNG\r\n\x1a\n" + b"corrupted_payload_data"
    upload = UploadFile(filename="broken.png", file=io.BytesIO(corrupted))
    with pytest.raises(FileValidationError) as exc:
        await validate_and_save_image(upload, max_upload_bytes=1024 * 1024, temp_dir=tmp_path)
    assert exc.value.code == "CORRUPTED_IMAGE"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_oversized_upload_rejected(tmp_path):
    raw = _make_png_bytes()
    upload = UploadFile(filename="large.png", file=io.BytesIO(raw))
    with pytest.raises(FileValidationError) as exc:
        await validate_and_save_image(upload, max_upload_bytes=50, temp_dir=tmp_path)
    assert exc.value.code == "FILE_TOO_LARGE"
    assert list(tmp_path.iterdir()) == []


def test_safe_remove_file_handles_none_and_missing(tmp_path):
    assert safe_remove_file(None) is False
    assert safe_remove_file(Path(tmp_path) / "does_not_exist.png") is False
