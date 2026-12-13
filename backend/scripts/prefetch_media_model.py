"""Build-time prefetch and validation script for the ONNX deepfake model.

Used during Render buildCommand (`python -m scripts.prefetch_media_model`) so
the MIT-licensed CommunityForensics ViT ONNX weights are cached inside the
deploy slug and validated before startup.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.services.media_analyzer import _get_onnx_session, _resolve_model_dir  # noqa: E402


def main() -> int:
    settings = get_settings()
    if not settings.media_model_enabled:
        print("MEDIA_MODEL_ENABLED is false; skipping model prefetch.")
        return 0

    model_dir = _resolve_model_dir(settings)
    print(f"Prefetching and validating ONNX media model in {model_dir}...")
    session, input_name = _get_onnx_session(settings)
    model_file = model_dir / "model.onnx"
    print(
        f"ONNX model verified: file={model_file.name}, "
        f"bytes={model_file.stat().st_size}, input={input_name}, "
        f"providers={session.get_providers()}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
