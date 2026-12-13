"""Pretrained ONNX deepfake & synthetic media analyzer (CPU-compatible).

Integrates `buildborderless/CommunityForensics-DeepfakeDet-ViT` (MIT License,
CVPR 2025 arXiv:2411.04125) via ONNX Runtime alongside OpenCV Haar face
detection and OpenCV video keyframe sampling.

Design principles:
- Never fabricate model results; return `unavailable` if model weights or runtime
  cannot be loaded.
- Distinguish face-region manipulation signals from full-frame synthetic/AI
  image signals.
- Surface `unable_to_assess` when model output falls in an ambiguous/inconclusive
  confidence zone.
- Label model scores honestly as non-calibrated heuristic/model scores, never
  definitive proof of authenticity or tampering.
"""

from __future__ import annotations

import json
import math
import os
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import httpx
import numpy as np
from PIL import Image

from app.core.config import Settings
from app.schemas.analysis import AnalysisResponse, Indicator, RiskLevel
from app.utils.file_validation import ValidatedMediaUpload

MODEL_REPO_ID = "buildborderless/CommunityForensics-DeepfakeDet-ViT"
MODEL_LICENSE = "MIT"
MODEL_PAPER = "Park & Owens, Community Forensics (CVPR 2025, arXiv:2411.04125)"
HF_BASE_URL = f"https://huggingface.co/{MODEL_REPO_ID}/resolve/main"

# Exact CLIP normalization parameters from repository preprocessor_config.json
CLIP_MEAN = np.array([0.48145466, 0.4578275, 0.40821073], dtype=np.float32)
CLIP_STD = np.array([0.26862954, 0.26130258, 0.27577711], dtype=np.float32)
SHORTEST_EDGE = 440
CROP_SIZE = 384

_MODEL_LOCK = threading.Lock()
_SESSION_CACHE: Dict[str, Any] = {}


class MediaModelUnavailableError(RuntimeError):
    """Raised when the ONNX deepfake model or runtime cannot be initialized."""


def _resolve_model_dir(settings: Settings) -> Path:
    raw = Path(settings.media_model_dir)
    if raw.is_absolute():
        return raw
    backend_root = Path(__file__).resolve().parents[2]
    return backend_root / raw


MIN_ONNX_BYTES = 50_000_000  # Official FP32 model.onnx is ~87.4 MB


def _ensure_model_files(model_dir: Path, auto_download: bool) -> Path:
    """Ensure ONNX weights and config exist locally, downloading atomically if allowed."""
    model_path = model_dir / "model.onnx"
    config_path = model_dir / "config.json"

    if (
        model_path.exists()
        and model_path.stat().st_size >= MIN_ONNX_BYTES
        and config_path.exists()
    ):
        _verify_model_config(config_path)
        return model_path

    if not auto_download:
        raise MediaModelUnavailableError(
            "Deepfake detection weights are missing or incomplete locally and automatic download is disabled."
        )

    model_dir.mkdir(parents=True, exist_ok=True)
    downloads = [
        ("config.json", config_path, 100),
        ("preprocessor_config.json", model_dir / "preprocessor_config.json", 50),
        ("LICENSE", model_dir / "LICENSE", 50),
        ("onnx/model.onnx", model_path, MIN_ONNX_BYTES),
    ]

    for remote_rel, local_target, min_size in downloads:
        if local_target.exists() and local_target.stat().st_size >= min_size:
            continue
        tmp_target = local_target.with_suffix(local_target.suffix + ".part")
        try:
            with httpx.stream(
                "GET",
                f"{HF_BASE_URL}/{remote_rel}",
                follow_redirects=True,
                timeout=120.0,
            ) as resp:
                resp.raise_for_status()
                with open(tmp_target, "wb") as handle:
                    for chunk in resp.iter_bytes(65536):
                        handle.write(chunk)
            if tmp_target.stat().st_size < min_size:
                raise MediaModelUnavailableError(
                    f"Downloaded file '{local_target.name}' is smaller than expected."
                )
            tmp_target.replace(local_target)
        except MediaModelUnavailableError:
            tmp_target.unlink(missing_ok=True)
            raise
        except Exception as exc:
            tmp_target.unlink(missing_ok=True)
            raise MediaModelUnavailableError(
                "Could not obtain the pretrained ONNX model weights from Hugging Face Hub."
            ) from exc

    _verify_model_config(config_path)
    return model_path


def _verify_model_config(config_path: Path) -> None:
    """Verify the July 2026 corrected CommunityForensics ViT config assertions."""
    try:
        cfg = json.loads(config_path.read_text(encoding="utf-8"))
        if (
            cfg.get("num_labels") != 1
            or cfg.get("num_attention_heads") != 6
            or cfg.get("intermediate_size") != 1536
        ):
            raise MediaModelUnavailableError(
                "Local model config.json does not match expected ViT-Small architecture."
            )
    except MediaModelUnavailableError:
        raise
    except Exception as exc:
        raise MediaModelUnavailableError("Could not validate model config.json.") from exc


def get_media_capabilities(settings: Settings) -> Dict[str, Any]:
    """Report live readiness of the ONNX media analysis engine without failing startup."""
    if not settings.media_model_enabled:
        return {
            "available": False,
            "model_id": MODEL_REPO_ID,
            "license": MODEL_LICENSE,
            "reason": "Media analysis is disabled by configuration (MEDIA_MODEL_ENABLED=false).",
        }
    try:
        import onnxruntime  # noqa: F401
    except ImportError:
        return {
            "available": False,
            "model_id": MODEL_REPO_ID,
            "license": MODEL_LICENSE,
            "reason": "onnxruntime is not installed in this environment.",
        }

    model_dir = _resolve_model_dir(settings)
    model_path = model_dir / "model.onnx"
    weights_cached = (
        model_path.exists()
        and model_path.stat().st_size >= MIN_ONNX_BYTES
        and (model_dir / "config.json").exists()
    )
    available = weights_cached or settings.media_model_auto_download
    return {
        "available": available,
        "weights_cached": weights_cached,
        "model_id": MODEL_REPO_ID,
        "license": MODEL_LICENSE,
        "runtime": "onnxruntime-cpu",
        "reason": None if available else "Model weights are not cached locally.",
    }


def _get_onnx_session(settings: Settings):
    """Load and cache the CPU ONNX Runtime InferenceSession thread-safely."""
    if not settings.media_model_enabled:
        raise MediaModelUnavailableError("Media analysis is disabled by configuration.")

    model_dir = _resolve_model_dir(settings)
    cache_key = str(model_dir.resolve())

    with _MODEL_LOCK:
        if cache_key in _SESSION_CACHE:
            return _SESSION_CACHE[cache_key]

        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise MediaModelUnavailableError("onnxruntime is not installed.") from exc

        model_path = _ensure_model_files(model_dir, settings.media_model_auto_download)
        try:
            sess_opts = ort.SessionOptions()
            sess_opts.intra_op_num_threads = min(4, max(1, os.cpu_count() or 2))
            session = ort.InferenceSession(
                str(model_path),
                sess_options=sess_opts,
                providers=["CPUExecutionProvider"],
            )
            input_name = session.get_inputs()[0].name
        except Exception as exc:
            raise MediaModelUnavailableError(
                "Failed to initialize ONNX Runtime CPU session for media model."
            ) from exc

        _SESSION_CACHE[cache_key] = (session, input_name)
        return session, input_name


def _preprocess_pil_image(rgb_image: Image.Image) -> np.ndarray:
    """Apply exact documented preprocessing: shortest edge 440, center crop 384, CLIP norm."""
    if rgb_image.mode != "RGB":
        rgb_image = rgb_image.convert("RGB")

    width, height = rgb_image.size
    min_dim = max(1, min(width, height))
    scale = SHORTEST_EDGE / float(min_dim)
    new_w = max(CROP_SIZE, int(round(width * scale)))
    new_h = max(CROP_SIZE, int(round(height * scale)))

    resized = rgb_image.resize((new_w, new_h), Image.Resampling.BICUBIC)
    left = max(0, (new_w - CROP_SIZE) // 2)
    top = max(0, (new_h - CROP_SIZE) // 2)
    cropped = resized.crop((left, top, left + CROP_SIZE, top + CROP_SIZE))

    arr = np.asarray(cropped, dtype=np.float32) / 255.0
    arr = (arr - CLIP_MEAN) / CLIP_STD
    arr = np.transpose(arr, (2, 0, 1))
    return np.expand_dims(arr, axis=0).astype(np.float32)


def _sigmoid(logit: float) -> float:
    if logit >= 0:
        z = math.exp(-logit)
        return 1.0 / (1.0 + z)
    z = math.exp(logit)
    return z / (1.0 + z)


def _infer_pil_image(session, input_name: str, rgb_image: Image.Image) -> int:
    """Run ONNX model on one RGB image and return 0-100 synthetic-signal score."""
    tensor = _preprocess_pil_image(rgb_image)
    outputs = session.run(None, {input_name: tensor})
    raw_logit = float(np.asarray(outputs[0]).reshape(-1)[0])
    prob = _sigmoid(raw_logit)
    return int(round(max(0.0, min(1.0, prob)) * 100))


def _detect_faces_rgb(rgb_image: Image.Image) -> List[Tuple[int, int, int, int]]:
    """Detect frontal faces using OpenCV Haar Cascade, sorted largest-first."""
    if not hasattr(cv2, "CascadeClassifier") or not hasattr(cv2, "data"):
        return []
    cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    if not cascade_path.exists():
        return []
    cascade = cv2.CascadeClassifier(str(cascade_path))
    if cascade.empty():
        return []

    np_rgb = np.asarray(rgb_image.convert("RGB"))
    gray = cv2.cvtColor(np_rgb, cv2.COLOR_RGB2GRAY)
    faces = cascade.detectMultiScale(
        gray,
        scaleFactor=1.1,
        minNeighbors=5,
        minSize=(48, 48),
    )
    if len(faces) == 0:
        return []

    boxes = [(int(x), int(y), int(w), int(h)) for (x, y, w, h) in faces]
    boxes.sort(key=lambda b: b[2] * b[3], reverse=True)
    return boxes


def _crop_face_with_padding(
    rgb_image: Image.Image,
    box: Tuple[int, int, int, int],
    pad_ratio: float = 0.35,
) -> Image.Image:
    """Crop a detected face with surrounding context padding for ViT inspection."""
    img_w, img_h = rgb_image.size
    x, y, w, h = box
    pad_x = int(round(w * pad_ratio))
    pad_y = int(round(h * pad_ratio))
    left = max(0, x - pad_x)
    top = max(0, y - pad_y)
    right = min(img_w, x + w + pad_x)
    bottom = min(img_h, y + h + pad_y)
    return rgb_image.crop((left, top, right, bottom))


def _classify_score_band(score: int, mixed_frame_signals: bool = False) -> Tuple[RiskLevel, bool]:
    """Map 0-100 model score to RiskLevel, surfacing `unable_to_assess` when inconclusive."""
    if score >= 75:
        return "high", False
    if score >= 60:
        return "medium", False
    if 35 <= score <= 59 or mixed_frame_signals:
        return "unable_to_assess", True
    return "low", False


def _shared_limitations(is_video: bool, faces_detected_total: int) -> List[str]:
    limitations = [
        (
            "Model scores (0–100) reflect spatial transformer outputs, not calibrated real-world "
            "fraud probabilities or definitive proof of authenticity or manipulation."
        ),
        (
            "This model (CommunityForensics ViT-Small) was trained broadly on AI-generated imagery; "
            "detection accuracy can drop on unseen manipulation techniques, heavy re-compression, or subtle edits."
        ),
        (
            "Face-region inspection relies on frontal face detection and can miss side profiles, "
            "occluded faces, or non-facial splicing."
        ),
    ]
    if is_video:
        limitations.append(
            "Video inspection samples discrete spatial keyframes and does not analyze audio tracks, "
            "voice cloning, or temporal lip-sync dynamics."
        )
    if faces_detected_total == 0:
        limitations.append(
            "No frontal faces were detected; assessment reflects full-frame synthetic artifacts only."
        )
    return limitations


def _shared_recommendations() -> List[str]:
    return [
        "Treat automated deepfake/synthetic scores as supporting signals only—never as conclusive proof.",
        "If someone requests money or urgent action in a video or photo, verify by calling back on a known, trusted phone number.",
        "Cross-check suspicious media against original news outlets, official channels, or independent reverse verification.",
    ]


def build_media_unavailable_response(reason: str) -> AnalysisResponse:
    """Return structured unavailable response when model runtime/weights cannot run."""
    return AnalysisResponse(
        status="unavailable",
        analysis_type="media",
        risk_level="unable_to_assess",
        risk_score=None,
        score_type=None,
        summary=(
            "Media deepfake analysis is currently unavailable in this runtime environment. "
            f"{reason}"
        ),
        indicators=[
            Indicator(
                code="media_model_unavailable",
                label="Deepfake detection model unavailable",
                description=reason,
                severity="info",
            )
        ],
        recommendations=_shared_recommendations(),
        limitations=[
            reason,
            "PayRakshak AI never fabricates deepfake results when model inference cannot run.",
        ],
        metadata={
            "model_id": MODEL_REPO_ID,
            "model_license": MODEL_LICENSE,
            "model_integrated": True,
            "runtime_available": False,
        },
    )


def _analyze_image(upload: ValidatedMediaUpload, session, input_name: str) -> AnalysisResponse:
    with Image.open(upload.temp_path) as opened:
        rgb_img = opened.convert("RGB")

    full_frame_score = _infer_pil_image(session, input_name, rgb_img)
    faces = _detect_faces_rgb(rgb_img)
    faces_detected = len(faces)

    face_scores: List[int] = []
    for box in faces[:3]:
        face_crop = _crop_face_with_padding(rgb_img, box)
        face_scores.append(_infer_pil_image(session, input_name, face_crop))

    max_face_score: Optional[int] = max(face_scores) if face_scores else None
    overall_score = (
        max(full_frame_score, max_face_score)
        if max_face_score is not None and max_face_score >= 60
        else full_frame_score
    )
    if max_face_score is not None and 35 <= max_face_score <= 59 and overall_score < 35:
        overall_score = max_face_score

    risk_level, is_inconclusive = _classify_score_band(overall_score)

    indicators: List[Indicator] = []
    if full_frame_score >= 60:
        indicators.append(
            Indicator(
                code="full_frame_synthetic_cues",
                label="Full-frame AI-generated / synthetic image cues",
                description=(
                    f"Whole-image transformer score is {full_frame_score}/100, suggesting spatial "
                    "patterns associated with AI-generated or synthetically rendered imagery."
                ),
                severity="high" if full_frame_score >= 75 else "medium",
            )
        )

    if max_face_score is not None and max_face_score >= 60:
        indicators.append(
            Indicator(
                code="face_region_manipulation_cues",
                label="Face-region manipulation cues",
                description=(
                    f"Detected {faces_detected} face(s); highest cropped face-region score is "
                    f"{max_face_score}/100, indicating possible localized facial manipulation or synthesis."
                ),
                severity="high" if max_face_score >= 75 else "medium",
            )
        )

    if faces_detected > 1:
        indicators.append(
            Indicator(
                code="multiple_faces_detected",
                label=f"Multiple faces detected ({faces_detected})",
                description=(
                    f"Inspected the top {min(3, faces_detected)} largest faces individually to avoid "
                    "diluting localized facial edits."
                ),
                severity="info",
            )
        )
    elif faces_detected == 0:
        indicators.append(
            Indicator(
                code="no_faces_detected",
                label="No frontal faces detected",
                description=(
                    "Evaluation covers general AI-generated / full-frame synthetic patterns only; "
                    "dedicated face-swap region isolation did not apply."
                ),
                severity="info",
            )
        )

    if is_inconclusive:
        indicators.append(
            Indicator(
                code="inconclusive_confidence",
                label="Inconclusive / borderline model confidence",
                description=(
                    f"Score ({overall_score}/100) falls in the ambiguous boundary range (35–59). "
                    "The model cannot reliably separate authentic photography from manipulation here."
                ),
                severity="info",
            )
        )

    if risk_level == "high":
        summary = (
            f"Strong synthetic or manipulation indicators were detected (model score {overall_score}/100). "
            "Verify the image independently before trusting it—this is a probabilistic signal, not proof."
        )
    elif risk_level == "medium":
        summary = (
            f"Moderate synthetic or manipulation indicators were detected (model score {overall_score}/100). "
            "Treat the image cautiously and confirm its origin independently."
        )
    elif risk_level == "unable_to_assess":
        summary = (
            f"Inconclusive assessment (model score {overall_score}/100). Confidence is insufficient "
            "to indicate either low risk or manipulation—verify independently."
        )
    else:
        summary = (
            f"Low synthetic/manipulation indicators detected (model score {overall_score}/100). "
            "This does not prove the image is authentic or unedited."
        )

    return AnalysisResponse(
        status="completed",
        analysis_type="media",
        risk_level=risk_level,
        risk_score=overall_score,
        score_type="model",
        summary=summary,
        indicators=indicators,
        recommendations=_shared_recommendations(),
        limitations=_shared_limitations(is_video=False, faces_detected_total=faces_detected),
        metadata={
            "media_kind": "image",
            "detected_mime": upload.detected_mime,
            "dimensions": f"{upload.width}x{upload.height}",
            "byte_size": upload.byte_size,
            "model_id": MODEL_REPO_ID,
            "model_license": MODEL_LICENSE,
            "model_paper": MODEL_PAPER,
            "analysis_scope": "face_and_full_frame" if faces_detected > 0 else "full_frame_ai_generation",
            "faces_detected": faces_detected,
            "full_frame_score": full_frame_score,
            "face_region_scores": face_scores,
            "max_face_score": max_face_score,
        },
    )


def _analyze_video(
    upload: ValidatedMediaUpload,
    session,
    input_name: str,
    max_video_frames: int,
) -> AnalysisResponse:
    cap = cv2.VideoCapture(str(upload.temp_path))
    if not cap.isOpened():
        raise ValueError("Could not open uploaded video for frame sampling.")

    frame_results: List[Dict[str, Any]] = []
    try:
        total_frames = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or upload.frame_count or 1))
        fps = float(cap.get(cv2.CAP_PROP_FPS) or upload.fps or 0.0)
        sample_count = min(max_video_frames, total_frames)

        if sample_count == 1:
            indices = [0]
        else:
            indices = sorted(
                {int(round(i * (total_frames - 1) / (sample_count - 1))) for i in range(sample_count)}
            )

        for frame_idx in indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ok, bgr_frame = cap.read()
            if not ok or bgr_frame is None:
                continue

            rgb_frame = Image.fromarray(cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB))
            full_score = _infer_pil_image(session, input_name, rgb_frame)
            faces = _detect_faces_rgb(rgb_frame)
            face_score: Optional[int] = None
            if faces:
                top_face_crop = _crop_face_with_padding(rgb_frame, faces[0])
                face_score = _infer_pil_image(session, input_name, top_face_crop)

            frame_score = (
                max(full_score, face_score)
                if face_score is not None and face_score >= 60
                else full_score
            )
            if face_score is not None and 35 <= face_score <= 59 and frame_score < 35:
                frame_score = face_score

            timestamp_sec = round(frame_idx / fps, 2) if fps > 0 else 0.0
            frame_results.append(
                {
                    "frame_index": frame_idx,
                    "timestamp_sec": timestamp_sec,
                    "faces_detected": len(faces),
                    "full_frame_score": full_score,
                    "face_region_score": face_score,
                    "frame_score": frame_score,
                }
            )
    finally:
        cap.release()

    if not frame_results:
        return AnalysisResponse(
            status="completed",
            analysis_type="media",
            risk_level="unable_to_assess",
            risk_score=None,
            score_type=None,
            summary="No video frames could be decoded reliably for analysis.",
            indicators=[
                Indicator(
                    code="no_decodable_frames",
                    label="Unable to decode video frames",
                    description="OpenCV could not extract valid frames from the uploaded video stream.",
                    severity="info",
                )
            ],
            recommendations=_shared_recommendations(),
            limitations=_shared_limitations(is_video=True, faces_detected_total=0),
            metadata={
                "media_kind": "video",
                "detected_mime": upload.detected_mime,
                "model_id": MODEL_REPO_ID,
                "model_license": MODEL_LICENSE,
            },
        )

    scores = [f["frame_score"] for f in frame_results]
    full_scores = [f["full_frame_score"] for f in frame_results]
    face_scores = [f["face_region_score"] for f in frame_results if f["face_region_score"] is not None]
    total_faces_seen = sum(f["faces_detected"] for f in frame_results)
    max_faces_in_frame = max(f["faces_detected"] for f in frame_results)

    mean_score = int(round(sum(scores) / len(scores)))
    peak_score = max(scores)
    overall_score = int(round(0.6 * mean_score + 0.4 * peak_score))
    elevated_frames = sum(1 for s in scores if s >= 60)
    mixed_signals = elevated_frames > 0 and overall_score < 60

    risk_level, is_inconclusive = _classify_score_band(overall_score, mixed_frame_signals=mixed_signals)

    indicators: List[Indicator] = []
    if max(full_scores) >= 60:
        indicators.append(
            Indicator(
                code="video_full_frame_synthetic_cues",
                label="Sampled frames show full-frame synthetic cues",
                description=(
                    f"Across {len(frame_results)} sampled frame(s), full-frame scores averaged "
                    f"{round(sum(full_scores) / len(full_scores))}/100 (peak {max(full_scores)}/100)."
                ),
                severity="high" if max(full_scores) >= 75 else "medium",
            )
        )

    if face_scores and max(face_scores) >= 60:
        indicators.append(
            Indicator(
                code="video_face_manipulation_cues",
                label="Sampled frames show face-region manipulation cues",
                description=(
                    f"Face crops in sampled frames scored up to {max(face_scores)}/100 "
                    f"(average {round(sum(face_scores) / len(face_scores))}/100)."
                ),
                severity="high" if max(face_scores) >= 75 else "medium",
            )
        )

    if total_faces_seen == 0:
        indicators.append(
            Indicator(
                code="no_faces_detected",
                label="No frontal faces detected in sampled frames",
                description=(
                    "No frontal faces were detected in the sampled keyframes. Video assessment reflects "
                    "general synthetic scene patterns only and cannot isolate facial swaps."
                ),
                severity="info",
            )
        )
    elif max_faces_in_frame > 1:
        indicators.append(
            Indicator(
                code="multiple_faces_detected",
                label=f"Multiple faces observed (up to {max_faces_in_frame} per frame)",
                description=(
                    "Primary (largest) frontal face per sampled frame was cropped and inspected alongside "
                    "the full frame."
                ),
                severity="info",
            )
        )

    if is_inconclusive:
        indicators.append(
            Indicator(
                code="inconclusive_confidence",
                label="Inconclusive frame-level assessment",
                description=(
                    f"Aggregated score ({overall_score}/100; {elevated_frames}/{len(frame_results)} elevated frames) "
                    "is borderline or mixed across frames. Verify the video independently."
                ),
                severity="info",
            )
        )

    if risk_level == "high":
        summary = (
            f"Multiple sampled video frames show strong synthetic/manipulation indicators "
            f"(aggregate score {overall_score}/100, peak {peak_score}/100). Verify independently."
        )
    elif risk_level == "medium":
        summary = (
            f"Moderate synthetic/manipulation indicators detected across sampled video frames "
            f"(aggregate score {overall_score}/100, peak {peak_score}/100)."
        )
    elif risk_level == "unable_to_assess":
        summary = (
            f"Inconclusive video assessment (aggregate score {overall_score}/100, peak {peak_score}/100). "
            "Model signals were borderline or inconsistent across frames—verify independently."
        )
    else:
        summary = (
            f"Low synthetic/manipulation indicators across {len(frame_results)} sampled frame(s) "
            f"(aggregate score {overall_score}/100). This does not guarantee the video is genuine."
        )

    return AnalysisResponse(
        status="completed",
        analysis_type="media",
        risk_level=risk_level,
        risk_score=overall_score,
        score_type="model",
        summary=summary,
        indicators=indicators,
        recommendations=_shared_recommendations(),
        limitations=_shared_limitations(is_video=True, faces_detected_total=total_faces_seen),
        metadata={
            "media_kind": "video",
            "detected_mime": upload.detected_mime,
            "dimensions": f"{upload.width}x{upload.height}",
            "byte_size": upload.byte_size,
            "duration_sec": upload.duration_sec,
            "fps": upload.fps,
            "total_frames_reported": upload.frame_count,
            "sampled_frames_count": len(frame_results),
            "elevated_frames_count": elevated_frames,
            "mean_frame_score": mean_score,
            "peak_frame_score": peak_score,
            "faces_detected_total": total_faces_seen,
            "max_faces_in_frame": max_faces_in_frame,
            "frame_assessments": frame_results,
            "model_id": MODEL_REPO_ID,
            "model_license": MODEL_LICENSE,
            "model_paper": MODEL_PAPER,
            "analysis_scope": "face_and_full_frame_keyframes" if total_faces_seen > 0 else "full_frame_keyframes",
        },
    )


def analyze_media_upload(upload: ValidatedMediaUpload, settings: Settings) -> AnalysisResponse:
    """Run genuine ONNX deepfake/synthetic media analysis on a validated image or video."""
    try:
        session, input_name = _get_onnx_session(settings)
    except MediaModelUnavailableError as exc:
        return build_media_unavailable_response(str(exc))

    try:
        if upload.media_kind == "image":
            return _analyze_image(upload, session, input_name)
        return _analyze_video(upload, session, input_name, settings.max_video_frames)
    except Exception:
        return AnalysisResponse(
            status="error",
            analysis_type="media",
            risk_level="unable_to_assess",
            risk_score=None,
            score_type=None,
            summary="Model inference failed while processing the uploaded media file.",
            indicators=[
                Indicator(
                    code="media_inference_failed",
                    label="Model inference error",
                    description="An internal error occurred during frame preprocessing or ONNX inference.",
                    severity="info",
                )
            ],
            recommendations=_shared_recommendations(),
            limitations=_shared_limitations(
                is_video=(upload.media_kind == "video"),
                faces_detected_total=0,
            ),
            metadata={
                "media_kind": upload.media_kind,
                "model_id": MODEL_REPO_ID,
                "model_license": MODEL_LICENSE,
            },
        )
