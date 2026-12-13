"""OCR engine wrapper supporting Tesseract and RapidOCR without fabricated output.

Never returns hard-coded or simulated OCR text. If no supported OCR engine is
available in the runtime environment, reports `available=False` honestly.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional

from app.core.config import Settings


@dataclass(frozen=True)
class OcrExtractionResult:
    """Result returned by the OCR service wrapper."""

    available: bool
    engine: Optional[str]
    text: str = ""
    error: Optional[str] = None


def _resolve_tesseract_cmd(settings: Settings) -> Optional[str]:
    """Return path to Tesseract executable if configured or present on PATH."""
    if settings.tesseract_cmd:
        cmd_path = Path(settings.tesseract_cmd)
        if cmd_path.exists() and cmd_path.is_file():
            return str(cmd_path)
        return None
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if Path(candidate).exists():
            return candidate
    return None


def _pytesseract_installed() -> bool:
    try:
        import pytesseract  # noqa: F401
        return True
    except ImportError:
        return False


def _rapidocr_installed() -> bool:
    try:
        from rapidocr import RapidOCR  # noqa: F401
        return True
    except ImportError:
        try:
            from rapidocr_onnxruntime import RapidOCR  # noqa: F401
            return True
        except ImportError:
            return False


@lru_cache(maxsize=1)
def _get_rapidocr_instance():
    try:
        from rapidocr import RapidOCR
        return ("rapidocr", RapidOCR())
    except ImportError:
        from rapidocr_onnxruntime import RapidOCR
        return ("rapidocr-onnxruntime", RapidOCR())


def get_ocr_capabilities(settings: Settings) -> dict:
    """Inspect which real OCR engine is currently available in this environment."""
    mode = (settings.ocr_engine or "auto").strip().lower()

    if mode == "none":
        return {"available": False, "engine": None, "reason": "OCR is disabled by configuration (OCR_ENGINE=none)."}

    if mode in ("auto", "tesseract"):
        tesseract_path = _resolve_tesseract_cmd(settings)
        if tesseract_path and _pytesseract_installed():
            return {"available": True, "engine": "tesseract", "reason": None}
        if mode == "tesseract":
            return {
                "available": False,
                "engine": None,
                "reason": "Tesseract OCR binary or pytesseract is not available in this environment.",
            }

    if mode in ("auto", "rapidocr"):
        if _rapidocr_installed():
            return {"available": True, "engine": "rapidocr", "reason": None}
        if mode == "rapidocr":
            return {
                "available": False,
                "engine": None,
                "reason": "rapidocr is not installed in this environment.",
            }

    return {
        "available": False,
        "engine": None,
        "reason": "No supported OCR engine (Tesseract or RapidOCR) is available in this runtime environment.",
    }


def extract_text_from_image(image_path: Path, settings: Settings) -> OcrExtractionResult:
    """Run real OCR against a validated image file on disk."""
    caps = get_ocr_capabilities(settings)
    if not caps["available"]:
        return OcrExtractionResult(
            available=False,
            engine=None,
            error=caps["reason"],
        )

    engine = caps["engine"]
    try:
        if engine == "tesseract":
            import pytesseract
            from PIL import Image

            tesseract_cmd = _resolve_tesseract_cmd(settings)
            if tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

            with Image.open(image_path) as img:
                rgb_img = img.convert("RGB")
                extracted = pytesseract.image_to_string(rgb_img) or ""
            return OcrExtractionResult(available=True, engine="tesseract", text=extracted.strip())

        if engine == "rapidocr":
            engine_kind, ocr = _get_rapidocr_instance()
            output = ocr(str(image_path))
            lines = []
            # rapidocr v3 returns a RapidOCROutput object with `.txts`
            if hasattr(output, "txts") and output.txts:
                lines = [t.strip() for t in output.txts if isinstance(t, str) and t.strip()]
            elif isinstance(output, tuple) and output[0]:
                # Legacy rapidocr-onnxruntime returns (items, elapsed)
                for item in output[0]:
                    if isinstance(item, (list, tuple)) and len(item) >= 2 and isinstance(item[1], str):
                        text_piece = item[1].strip()
                        if text_piece:
                            lines.append(text_piece)
            return OcrExtractionResult(
                available=True,
                engine=engine_kind,
                text="\n".join(lines).strip(),
            )
    except Exception:
        return OcrExtractionResult(
            available=True,
            engine=engine,
            error="OCR processing failed while reading the image.",
        )

    return OcrExtractionResult(
        available=False,
        engine=None,
        error="Configured OCR engine could not be initialized.",
    )
