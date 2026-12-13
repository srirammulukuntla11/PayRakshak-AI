"""Strict upload validation for payment screenshots.

Validates file size limits, inspects actual image headers and decodes the image
with Pillow rather than trusting client-supplied filenames or MIME types, and
writes validated content to a generated temporary filename.
"""

from __future__ import annotations

import io
import tempfile
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from fastapi import UploadFile
from PIL import Image, UnidentifiedImageError

# Guard against decompression-bomb images (e.g., 50MP+ zip-like PNGs)
Image.MAX_IMAGE_PIXELS = 25_000_000

ALLOWED_FORMAT_TO_MIME: Final[dict[str, tuple[str, str]]] = {
    "PNG": ("image/png", ".png"),
    "JPEG": ("image/jpeg", ".jpg"),
    "WEBP": ("image/webp", ".webp"),
}


class FileValidationError(ValueError):
    """Raised when an uploaded file fails size, format, or integrity checks."""

    def __init__(self, code: str, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class ValidatedImageUpload:
    """Metadata and temporary path for a validated image upload."""

    temp_path: Path
    detected_format: str
    detected_mime: str
    byte_size: int
    width: int
    height: int


def _detect_magic_format(header: bytes) -> str | None:
    """Inspect magic bytes of the uploaded payload for supported raster images."""
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if header.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "WEBP"
    return None


async def validate_and_save_image(
    upload: UploadFile,
    max_upload_bytes: int,
    temp_dir: Path | None = None,
) -> ValidatedImageUpload:
    """Read an UploadFile safely up to max_upload_bytes, verify image decoding,
    and save to a safe generated temporary file.

    Caller is responsible for cleaning up `temp_path` in a `finally` block.
    """
    if upload is None:
        raise FileValidationError("MISSING_FILE", "Please attach a payment screenshot image.", 422)

    chunks: list[bytes] = []
    total_bytes = 0
    chunk_size = 64 * 1024

    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > max_upload_bytes:
            max_mb = round(max_upload_bytes / (1024 * 1024), 2)
            raise FileValidationError(
                "FILE_TOO_LARGE",
                f"Uploaded image exceeds the maximum allowed size of {max_mb} MB.",
                413,
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise FileValidationError("EMPTY_FILE", "The uploaded file is empty.", 422)

    raw_bytes = b"".join(chunks)

    # Check magic bytes first before passing untrusted data to decoder
    magic_fmt = _detect_magic_format(raw_bytes[:16])
    if magic_fmt is None:
        raise FileValidationError(
            "UNSUPPORTED_FILE_TYPE",
            "Unsupported file content. Only valid PNG, JPEG, and WEBP images are accepted.",
            415,
        )

    # Verify structural integrity and decode pixels safely
    try:
        with Image.open(io.BytesIO(raw_bytes)) as img_verify:
            img_format = (img_verify.format or "").upper()
            img_verify.verify()

        with Image.open(io.BytesIO(raw_bytes)) as img_load:
            img_load.load()
            width, height = img_load.size
            actual_format = (img_load.format or img_format).upper()
    except Image.DecompressionBombError:
        raise FileValidationError(
            "IMAGE_TOO_LARGE_DIMENSIONS",
            "Image dimensions are excessively large and cannot be safely processed.",
            422,
        )
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        raise FileValidationError(
            "CORRUPTED_IMAGE",
            "The uploaded image appears corrupted or could not be decoded.",
            422,
        )

    if actual_format not in ALLOWED_FORMAT_TO_MIME:
        raise FileValidationError(
            "UNSUPPORTED_FILE_TYPE",
            "Unsupported image format. Please upload a PNG, JPEG, or WEBP screenshot.",
            415,
        )

    detected_mime, ext = ALLOWED_FORMAT_TO_MIME[actual_format]
    base_temp_dir = temp_dir or (Path(tempfile.gettempdir()) / "payrakshak_uploads")
    base_temp_dir.mkdir(parents=True, exist_ok=True)

    # Always generate an opaque UUID filename; never use user-provided paths or filenames
    safe_filename = f"pr_upload_{uuid.uuid4().hex}{ext}"
    temp_path = base_temp_dir / safe_filename
    temp_path.write_bytes(raw_bytes)

    return ValidatedImageUpload(
        temp_path=temp_path,
        detected_format=actual_format,
        detected_mime=detected_mime,
        byte_size=total_bytes,
        width=width,
        height=height,
    )


@dataclass(frozen=True)
class ValidatedMediaUpload:
    """Metadata and temporary path for a validated image or video media upload."""

    temp_path: Path
    media_kind: str  # "image" or "video"
    detected_format: str
    detected_mime: str
    byte_size: int
    width: int
    height: int
    frame_count: int = 1
    fps: float = 0.0
    duration_sec: float = 0.0


def _detect_video_magic_format(header: bytes) -> tuple[str, str, str] | None:
    """Inspect magic bytes for MP4/MOV, WEBM, or AVI video containers."""
    # ISO Base Media File Format (MP4 / QuickTime MOV): 'ftyp' at bytes 4..8
    if len(header) >= 12 and header[4:8] == b"ftyp":
        brand = header[8:12]
        if brand == b"qt  ":
            return ("MOV", "video/quicktime", ".mov")
        return ("MP4", "video/mp4", ".mp4")
    # EBML header (WebM / Matroska)
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return ("WEBM", "video/webm", ".webm")
    # RIFF AVI
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"AVI ":
        return ("AVI", "video/x-msvideo", ".avi")
    return None


async def validate_and_save_media(
    upload: UploadFile,
    max_image_bytes: int,
    max_video_bytes: int,
    temp_dir: Path | None = None,
) -> ValidatedMediaUpload:
    """Validate an image (PNG/JPEG/WEBP) or video (MP4/MOV/WEBM/AVI) upload safely.

    Enforces streaming size bounds, inspects magic bytes (not filename), decodes
    images with Pillow or videos with OpenCV VideoCapture, and saves to a generated
    UUID temporary filename. Caller must remove `temp_path` in a `finally` block.
    """
    if upload is None:
        raise FileValidationError("MISSING_FILE", "Please select an image or video file to analyze.", 422)

    hard_cap = max(max_image_bytes, max_video_bytes)
    chunks: list[bytes] = []
    total_bytes = 0
    chunk_size = 128 * 1024

    while True:
        chunk = await upload.read(chunk_size)
        if not chunk:
            break
        total_bytes += len(chunk)
        if total_bytes > hard_cap:
            max_mb = round(hard_cap / (1024 * 1024), 2)
            raise FileValidationError(
                "FILE_TOO_LARGE",
                f"Uploaded media exceeds the maximum allowed size of {max_mb} MB.",
                413,
            )
        chunks.append(chunk)

    if total_bytes == 0:
        raise FileValidationError("EMPTY_FILE", "The uploaded file is empty.", 422)

    raw_bytes = b"".join(chunks)
    header = raw_bytes[:32]

    image_magic = _detect_magic_format(header)
    if image_magic is not None:
        if total_bytes > max_image_bytes:
            max_img_mb = round(max_image_bytes / (1024 * 1024), 2)
            raise FileValidationError(
                "FILE_TOO_LARGE",
                f"Uploaded image exceeds the maximum allowed size of {max_img_mb} MB.",
                413,
            )
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img_verify:
                img_format = (img_verify.format or "").upper()
                img_verify.verify()
            with Image.open(io.BytesIO(raw_bytes)) as img_load:
                img_load.load()
                width, height = img_load.size
                actual_format = (img_load.format or img_format).upper()
        except Image.DecompressionBombError:
            raise FileValidationError(
                "IMAGE_TOO_LARGE_DIMENSIONS",
                "Image dimensions are excessively large and cannot be safely processed.",
                422,
            )
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
            raise FileValidationError(
                "CORRUPTED_MEDIA",
                "The uploaded image appears corrupted or could not be decoded.",
                422,
            )

        if actual_format not in ALLOWED_FORMAT_TO_MIME:
            raise FileValidationError(
                "UNSUPPORTED_FILE_TYPE",
                "Unsupported image format. Supported images: PNG, JPEG, WEBP.",
                415,
            )
        detected_mime, ext = ALLOWED_FORMAT_TO_MIME[actual_format]
        base_temp_dir = temp_dir or (Path(tempfile.gettempdir()) / "payrakshak_uploads")
        base_temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = base_temp_dir / f"pr_media_{uuid.uuid4().hex}{ext}"
        temp_path.write_bytes(raw_bytes)
        return ValidatedMediaUpload(
            temp_path=temp_path,
            media_kind="image",
            detected_format=actual_format,
            detected_mime=detected_mime,
            byte_size=total_bytes,
            width=width,
            height=height,
        )

    video_magic = _detect_video_magic_format(header)
    if video_magic is not None:
        if total_bytes > max_video_bytes:
            max_vid_mb = round(max_video_bytes / (1024 * 1024), 2)
            raise FileValidationError(
                "FILE_TOO_LARGE",
                f"Uploaded video exceeds the maximum allowed size of {max_vid_mb} MB.",
                413,
            )
        video_fmt, video_mime, ext = video_magic
        base_temp_dir = temp_dir or (Path(tempfile.gettempdir()) / "payrakshak_uploads")
        base_temp_dir.mkdir(parents=True, exist_ok=True)
        temp_path = base_temp_dir / f"pr_media_{uuid.uuid4().hex}{ext}"
        temp_path.write_bytes(raw_bytes)

        # Verify OpenCV can open the container and decode at least one frame
        try:
            import cv2

            cap = cv2.VideoCapture(str(temp_path))
            if not cap.isOpened():
                cap.release()
                temp_path.unlink(missing_ok=True)
                raise FileValidationError(
                    "CORRUPTED_MEDIA",
                    "The uploaded video container appears corrupted or cannot be opened.",
                    422,
                )
            ok, frame = cap.read()
            raw_frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            cap.release()

            if not ok or frame is None:
                temp_path.unlink(missing_ok=True)
                raise FileValidationError(
                    "CORRUPTED_MEDIA",
                    "No decodable video frames were found in the uploaded video.",
                    422,
                )

            height, width = frame.shape[:2]
            frame_count = max(1, raw_frame_count)
            duration_sec = round(frame_count / fps, 2) if fps > 0 else 0.0
        except FileValidationError:
            raise
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise FileValidationError(
                "CORRUPTED_MEDIA",
                "The uploaded video could not be decoded safely.",
                422,
            )

        return ValidatedMediaUpload(
            temp_path=temp_path,
            media_kind="video",
            detected_format=video_fmt,
            detected_mime=video_mime,
            byte_size=total_bytes,
            width=width,
            height=height,
            frame_count=frame_count,
            fps=round(fps, 2),
            duration_sec=duration_sec,
        )

    raise FileValidationError(
        "UNSUPPORTED_FILE_TYPE",
        "Unsupported media file. Upload a PNG, JPEG, or WEBP image, or an MP4, MOV, WEBM, or AVI video.",
        415,
    )
