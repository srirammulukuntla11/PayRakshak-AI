"""Comprehensive tests for image & video deepfake analysis pipeline."""

import io
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from app.services.media_analyzer import MediaModelUnavailableError


def _make_noise_image_bytes(fmt: str = "PNG", width: int = 400, height: int = 400) -> bytes:
    rng = np.random.default_rng(7)
    arr = np.clip(128 + rng.normal(0, 26, (height, width, 3)), 0, 255).astype(np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format=fmt)
    return buf.getvalue()


def _make_video_bytes(ext: str = ".mp4", frames: int = 6) -> bytes:
    fourcc_code = "mp4v" if ext == ".mp4" else "MJPG"
    rng = np.random.default_rng(11)
    with tempfile.TemporaryDirectory() as tmpdir:
        out_path = Path(tmpdir) / f"sample{ext}"
        writer = cv2.VideoWriter(
            str(out_path),
            cv2.VideoWriter_fourcc(*fourcc_code),
            6.0,
            (320, 240),
        )
        for idx in range(frames):
            frame = np.clip(110 + idx * 5 + rng.normal(0, 20, (240, 320, 3)), 0, 255).astype(np.uint8)
            writer.write(frame)
        writer.release()
        return out_path.read_bytes()


def test_real_onnx_inference_on_normal_image_and_cleanup(client):
    temp_upload_dir = Path(tempfile.gettempdir()) / "payrakshak_uploads"
    before = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()

    img_bytes = _make_noise_image_bytes("PNG")
    resp = client.post(
        "/api/analyze/media",
        files={"file": ("photo.png", img_bytes, "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["analysis_type"] == "media"
    assert data["score_type"] == "model"
    assert isinstance(data["risk_score"], int)
    assert 0 <= data["risk_score"] <= 100
    assert data["metadata"]["media_kind"] == "image"
    assert data["metadata"]["model_id"] == "buildborderless/CommunityForensics-DeepfakeDet-ViT"
    assert data["metadata"]["model_license"] == "MIT"

    after = set(temp_upload_dir.glob("*")) if temp_upload_dir.exists() else set()
    assert after == before


def test_manipulated_image_and_inconclusive_bands(client, monkeypatch):
    monkeypatch.setattr("app.services.media_analyzer._get_onnx_session", lambda settings: (object(), "pixel_values"))
    monkeypatch.setattr("app.services.media_analyzer._detect_faces_rgb", lambda img: [(40, 40, 120, 120)])

    # Simulate localized face manipulation (full frame low=20, face crop high=86)
    scores = iter([20, 86])
    monkeypatch.setattr("app.services.media_analyzer._infer_pil_image", lambda sess, inp, img: next(scores))

    img_bytes = _make_noise_image_bytes("JPEG")
    high_resp = client.post(
        "/api/analyze/media",
        files={"file": ("manipulated.jpg", img_bytes, "image/jpeg")},
    )
    assert high_resp.status_code == 200
    high_data = high_resp.json()
    assert high_data["risk_level"] == "high"
    assert high_data["risk_score"] == 86
    codes = {i["code"] for i in high_data["indicators"]}
    assert "face_region_manipulation_cues" in codes
    assert "full_frame_synthetic_cues" not in codes

    # Simulate ambiguous/inconclusive confidence (48/100)
    monkeypatch.setattr("app.services.media_analyzer._detect_faces_rgb", lambda img: [])
    monkeypatch.setattr("app.services.media_analyzer._infer_pil_image", lambda sess, inp, img: 48)
    inc_resp = client.post(
        "/api/analyze/media",
        files={"file": ("borderline.jpg", img_bytes, "image/jpeg")},
    )
    assert inc_resp.status_code == 200
    inc_data = inc_resp.json()
    assert inc_data["risk_level"] == "unable_to_assess"
    assert "inconclusive_confidence" in {i["code"] for i in inc_data["indicators"]}


def test_multiple_faces_detected_and_inspected_separately(client, monkeypatch):
    monkeypatch.setattr("app.services.media_analyzer._get_onnx_session", lambda settings: (object(), "pixel_values"))
    monkeypatch.setattr(
        "app.services.media_analyzer._detect_faces_rgb",
        lambda img: [(10, 10, 80, 80), (120, 20, 90, 90), (240, 40, 70, 70), (10, 200, 60, 60)],
    )
    # 1 full frame + top 3 largest faces = 4 calls
    seq = iter([15, 22, 78, 30])
    monkeypatch.setattr("app.services.media_analyzer._infer_pil_image", lambda sess, inp, img: next(seq))

    resp = client.post(
        "/api/analyze/media",
        files={"file": ("group.png", _make_noise_image_bytes("PNG"), "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["metadata"]["faces_detected"] == 4
    assert len(data["metadata"]["face_region_scores"]) == 3
    assert data["metadata"]["max_face_score"] == 78
    assert data["risk_level"] == "high"
    assert "multiple_faces_detected" in {i["code"] for i in data["indicators"]}


def test_real_onnx_video_with_no_detectable_faces(client):
    video_bytes = _make_video_bytes(".mp4", frames=6)
    resp = client.post(
        "/api/analyze/media",
        files={"file": ("clip.mp4", video_bytes, "video/mp4")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "completed"
    assert data["metadata"]["media_kind"] == "video"
    assert data["metadata"]["sampled_frames_count"] == 6
    assert data["metadata"]["faces_detected_total"] == 0
    assert data["metadata"]["analysis_scope"] == "full_frame_keyframes"
    assert "no_faces_detected" in {i["code"] for i in data["indicators"]}
    assert any("audio" in lim.lower() for lim in data["limitations"])


def test_manipulated_video_frame_aggregation(client, monkeypatch):
    monkeypatch.setattr("app.services.media_analyzer._get_onnx_session", lambda settings: (object(), "pixel_values"))
    monkeypatch.setattr("app.services.media_analyzer._detect_faces_rgb", lambda img: [(20, 20, 90, 90)])
    monkeypatch.setattr("app.services.media_analyzer._infer_pil_image", lambda sess, inp, img: 84)

    video_bytes = _make_video_bytes(".avi", frames=4)
    resp = client.post(
        "/api/analyze/media",
        files={"file": ("deepfake.avi", video_bytes, "video/x-msvideo")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] == "high"
    assert data["risk_score"] == 84
    assert data["metadata"]["mean_frame_score"] == 84
    assert data["metadata"]["peak_frame_score"] == 84
    assert "video_face_manipulation_cues" in {i["code"] for i in data["indicators"]}


def test_invalid_oversized_and_corrupted_media_uploads(client, monkeypatch):
    # 1. Invalid file format disguised as .mp4
    bad_type = client.post(
        "/api/analyze/media",
        files={"file": ("fake.mp4", b"<html>not a video</html>", "video/mp4")},
    )
    assert bad_type.status_code == 415
    assert bad_type.json()["code"] == "UNSUPPORTED_FILE_TYPE"

    # 2. Corrupted MP4 ftyp header with invalid body
    corrupted_mp4 = client.post(
        "/api/analyze/media",
        files={"file": ("broken.mp4", b"\x00\x00\x00\x18ftypmp42" + b"garbage_bytes" * 10, "video/mp4")},
    )
    assert corrupted_mp4.status_code == 422
    assert corrupted_mp4.json()["code"] == "CORRUPTED_MEDIA"

    # 3. Corrupted PNG
    corrupted_png = client.post(
        "/api/analyze/media",
        files={"file": ("broken.png", b"\x89PNG\r\n\x1a\n" + b"corrupt", "image/png")},
    )
    assert corrupted_png.status_code == 422
    assert corrupted_png.json()["code"] == "CORRUPTED_MEDIA"

    # 4. Oversized upload
    from app.core.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "max_media_image_mb", 0)
    monkeypatch.setattr(settings, "max_media_video_mb", 0)
    oversized = client.post(
        "/api/analyze/media",
        files={"file": ("big.png", _make_noise_image_bytes("PNG"), "image/png")},
    )
    assert oversized.status_code == 413
    assert oversized.json()["code"] == "FILE_TOO_LARGE"


def test_model_unavailable_and_inference_failure_never_fabricate(client, monkeypatch):
    img_bytes = _make_noise_image_bytes("PNG")

    def raise_unavailable(settings):
        raise MediaModelUnavailableError("Model weights unavailable in test.")

    monkeypatch.setattr("app.services.media_analyzer._get_onnx_session", raise_unavailable)
    unavail = client.post(
        "/api/analyze/media",
        files={"file": ("photo.png", img_bytes, "image/png")},
    )
    assert unavail.status_code == 503
    assert unavail.json()["status"] == "unavailable"
    assert unavail.json()["risk_level"] == "unable_to_assess"
    assert unavail.json()["risk_score"] is None

    # Runtime inference crash -> safe error + unable_to_assess
    monkeypatch.setattr("app.services.media_analyzer._get_onnx_session", lambda settings: (object(), "pixel_values"))

    def raise_runtime(*args, **kwargs):
        raise RuntimeError("Simulated ONNX failure")

    monkeypatch.setattr("app.services.media_analyzer._infer_pil_image", raise_runtime)
    err = client.post(
        "/api/analyze/media",
        files={"file": ("photo.png", img_bytes, "image/png")},
    )
    assert err.status_code == 200
    assert err.json()["status"] == "error"
    assert err.json()["risk_level"] == "unable_to_assess"
    assert err.json()["risk_score"] is None
