# PayRakshak AI — Deepfake Detection Model Research & Selection

**Date:** 2026-12-13  
**Target Environment:** Windows 11, 16 GB RAM, CPU-only inference (no NVIDIA GPU), Python 3.13 + FastAPI + ONNX Runtime.

---

## 1. Selection Criteria

Before integrating any deepfake/synthetic media detection model into PayRakshak AI (`SRS.md FR-05` and `IMPLEMENTATION.md Phase 6`), candidates were evaluated against:
1. **Clear, permissive open-source license** for both code and pretrained weights (MIT or Apache-2.0 preferred; unclear or missing licenses rejected).
2. **Modality support** (image analysis natively, plus video support via frame extraction and face-region analysis).
3. **Documented training dataset, architecture, evaluation metrics, and known limitations.**
4. **CPU feasibility** within 16 GB system RAM without requiring CUDA or multi-gigabyte PyTorch GPU runtimes.

---

## 2. Candidate Model Comparison

| Candidate | Architecture | Modalities | License | Training Dataset & Reported Evaluation | Weight Size / Runtime | CPU Suitability & Verdict |
|---|---|---|---|---|---|---|
| **`buildborderless/CommunityForensics-DeepfakeDet-ViT`** | ViT-Small (`vit_small_patch16_384.augreg_in21k_ft_in1k`, 384×384, single-logit sigmoid) | Image (native) + Video (via frame sampling & face detection) | **MIT** (explicit `LICENSE` file in repo; CVPR 2025 paper arXiv:2411.04125) | Trained on **CommunityForensics** (2.7M images across 4,803 generators / 15+ generator families, covering synthetic faces and general AI-generated imagery) | `onnx/model.onnx` (FP32): **87.4 MB** (`onnx/model_int8.onnx`: 23.0 MB). Runs directly via `onnxruntime` | **SELECTED.** Lightweight FP32 ONNX avoids quantization drift on out-of-distribution inputs, needs no GPU/PyTorch runtime, and covers modern generators. |
| **`onnx-community/Deep-Fake-Detector-v2-Model-ONNX`** (from `prithivMLmods/Deep-Fake-Detector-v2-Model`) | ViT-Base (`google/vit-base-patch16-224-in21k`, 224×224, 2-class softmax) | Image (native) + Video (frame-level) | **Apache-2.0** | Curated real vs. deepfake image dataset; model card reports 92.12% accuracy across 56,001 images (Deepfake F1: 0.9249, Realism F1: 0.9170) | `onnx/model.onnx` (FP32): **343 MB** (`model_int8.onnx`: 87.3 MB) | **Runner-up.** 4× larger FP32 weights; training dataset provenance is less transparently documented than CommunityForensics. |
| **`hamzenium/ViT-Deepfake-Classifier`** | ViT-Base (`google/vit-base-patch16-224-in21k`, 224×224, 2-class) | Image (native) | **MIT** | Fine-tuned on **OpenForensics** (16,000 train / 2,000 val / 2,000 test); reports 96.56% test accuracy on 2,000 test images | `model.safetensors`: **343 MB** (PyTorch/Transformers only; no official ONNX file) | **Not selected.** Requires full PyTorch + Transformers stack and larger memory footprint; trained on a single older face dataset. |
| **`dima806/deepfake_vs_real_image_detection`** | ViT-Base (`google/vit-base-patch16-224-in21k`, 224×224, 2-class) | Image (native) | **Apache-2.0** | Kaggle deepfake vs. real faces dataset (76,161 test images, 99.27% reported accuracy on that split) | `model.safetensors`: **343 MB** | **Rejected for production.** Model card explicitly warns of significant concept drift on newer AI generators due to ~3-year-old dataset. |
| **`Wvolf/ViT_Deepfake_Detection`** | ViT-Base (`google/vit-base-patch16-224-in21k`) | Image (native) | **Unspecified** (no license metadata in Hugging Face card) | MSc project dataset; reports 98.70% accuracy on its test set | `pytorch_model.bin`: **343 MB** | **Disqualified.** Missing explicit license declaration. |

---

## 3. Selected Model Details

**Selected Model:** `buildborderless/CommunityForensics-DeepfakeDet-ViT` (`onnx/model.onnx`, FP32)
- **Authors / Paper:** Jeongsoo Park & Andrew Owens (University of Michigan), *Community Forensics: Using Thousands of Generators to Train Fake Image Detectors* (CVPR 2025, [arXiv:2411.04125](https://arxiv.org/pdf/2411.04125)); Hugging Face & corrected ONNX packaging by Borderless / Ethix R&D.
- **License:** MIT License (compatible with commercial and open-source deployment; attribution preserved in documentation).
- **Why FP32 `onnx/model.onnx` (87.4 MB) over `model_int8.onnx` (23 MB):** The model card documents that uncalibrated dynamic INT8 quantization can diverge by 10–70 percentage points from FP32 on out-of-distribution generators. Because 87.4 MB FP32 runs comfortably within 16 GB RAM on CPU via `onnxruntime`, FP32 is used to preserve single-model fidelity.
- **Documented Preprocessing (`preprocessor_config.json`):**
  1. Convert to RGB.
  2. Resize shortest edge to `440` px preserving aspect ratio (`BICUBIC` resampling).
  3. Center-crop to `384 × 384`.
  4. Rescale to `[0, 1]` and normalize with CLIP statistics (`mean = [0.48145466, 0.4578275, 0.40821073]`, `std = [0.26862954, 0.26130258, 0.27577711]`).
  5. Channel-first `NCHW` float32 tensor `"pixel_values"`.
- **Output Interpretation:** Single raw logit (`num_labels = 1`) mapped via sigmoid `1 / (1 + exp(-logit))` to a heuristic synthetic-signal score in `[0, 1]` (scaled `0–100` for display, explicitly labeled as a non-calibrated model score rather than an absolute probability or proof).
- **Measured Local CPU Performance (Windows, `CPUExecutionProvider`):**
  - Model file size (`onnx/model.onnx`): **87,442,080 bytes (~83.4 MiB)**.
  - ONNX Runtime session load time: **0.367 s**.
  - Single-image inference latency (`384×384` tensor): **0.183 s**.
  - OpenCV compatibility note: requires `opencv-python>=4.8.0,<5.0.0` (OpenCV 4.x provides `cv2.CascadeClassifier` and bundled `haarcascade_frontalface_default.xml`, whereas OpenCV 5.1 removed `CascadeClassifier`).

---

## 4. Video & Face Manipulation Pipeline Design

Because `CommunityForensics-DeepfakeDet-ViT` is a spatial image model (trained primarily across synthetic/AI-generated imagery rather than dedicated temporal video deepfake datasets), PayRakshak AI combines it with OpenCV for honest multi-step media inspection:
1. **Image analysis:**
   - Detect faces using OpenCV Haar Cascade (`haarcascade_frontalface_default.xml`, BSD-3/Apache-2.0 bundled with `opencv-python`).
   - Run ViT ONNX inference on the full image (and, when faces are detected, also on padded face crops).
   - Distinguish clearly between **face-region manipulation cues** (localized face crops when faces are present) and **general AI-generated / full-frame synthetic cues**.
2. **Video analysis:**
   - Validate container and decode frames safely via OpenCV (`cv2.VideoCapture`) with strict file size, extension/magic-byte, and frame/duration bounds.
   - Sample evenly spaced keyframes across the video (capped for CPU latency, e.g., up to 8 frames).
   - Run face detection + ONNX model inference per sampled frame, returning per-frame scores, face counts, and an aggregated video assessment (`low`, `medium`, `high`, or `unable_to_assess` when unreadable/corrupted or borderline).
3. **Inconclusive / Honesty Guardrails:**
   - Scores near the decision boundary (e.g., `0.40–0.60` sigmoid output) or borderline signals never claim definitive real/fake status; borderline outputs surface `unable_to_assess` / `medium` with explicit inconclusive language.
   - Limitations always state that the detector can miss unfamiliar manipulation techniques, subtle local edits, heavy social-media re-compression, or audio-only deepfakes (audio is not analyzed).
