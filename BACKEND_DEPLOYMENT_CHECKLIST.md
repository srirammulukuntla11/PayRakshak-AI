# PayRakshak AI — Backend Deployment Checklist (Render)

**Inspection & Fix Date:** 2026-12-13  
**Target Platform:** Render Web Service (Linux)  
**Deployment Status:** Ready for Render configuration & deployment *(not yet deployed or pushed)*.

---

## 1. Readiness Summary by Area

| Area | Status | Summary |
|---|---|---|
| OpenCV Linux compatibility | **READY** | Replaced `opencv-python` with `opencv-python-headless>=4.8.0,<5.0.0` and upgraded `rapidocr-onnxruntime` (which pulled `opencv-python` transitively) to `rapidocr>=3.0.0,<4.0.0` (which depends cleanly on `opencv-python-headless`). Verified only `opencv-python-headless` (`4.14.0.94`) is installed. |
| Python version pin | **READY** | Pinned Python `3.12.8` via both `backend/.python-version` and `PYTHON_VERSION: "3.12.8"` in `render.yaml`. All dependencies in `backend/requirements.txt` declare Python 3.12+ compatibility. |
| Build-time ONNX model prefetch & validation | **READY** | Added `backend/scripts/prefetch_media_model.py` (invoked in `render.yaml` `buildCommand`) to download `config.json`, `preprocessor_config.json`, `LICENSE`, and `onnx/model.onnx` (`87,442,080` bytes), enforce size/config checks, and verify `onnxruntime.InferenceSession` load into the immutable deploy slug. |
| Root directory, start command & `$PORT` | **READY** | `render.yaml` configures `rootDir: backend`, `startCommand: uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and `healthCheckPath: /api/health`. |
| RapidOCR Linux runtime | **READY** | `rapidocr` (`3.10.1`) bundles `ch_ppocr_mobile_v2.0_cls_mobile.onnx`, `PP-OCRv6_det_small.onnx`, and `PP-OCRv6_rec_small.onnx` inside the package; zero system `tesseract-ocr` package needed. |
| Security, upload validation & logging | **READY** | Zero hardcoded secrets; `/docs` and `/redoc` disabled when `APP_ENV=production`; streaming upload caps + magic-byte/Pillow/OpenCV checks + `finally` `/tmp/payrakshak_uploads` cleanup verified; logs contain method/path/status/duration only. |
| CORS origin for Vercel | **NEEDS FIX (at deploy time)** | `FRONTEND_ORIGIN` in `render.yaml` is intentionally `sync: false` so you can enter your live Vercel URL (`https://<your-vercel-app>.vercel.app`) once Vercel is deployed. |
| Memory headroom on Render Free tier (512 MB) | **WARNING** | Combined `rapidocr` (~31.7 MB bundled ONNX models) + `CommunityForensics-DeepfakeDet-ViT` (`83.4 MiB` FP32 ONNX) + OpenCV video frames can peak near/above 512 MB RAM when both are triggered in the same worker. A `>= 1 GB` RAM plan (e.g., Render Standard 2 GB) is recommended for full multi-modal traffic. |

---

## 2. Changes Implemented

1. **`backend/requirements.txt`:**
   - Replaced `opencv-python>=4.8.0,<5.0.0` with `opencv-python-headless>=4.8.0,<5.0.0`.
   - Replaced `rapidocr-onnxruntime>=1.2.3` with `rapidocr>=3.0.0,<4.0.0` (eliminating the transitive GUI `opencv-python` conflict).
   - Bounded `numpy>=1.26.0,<3.0.0`.
2. **`backend/.python-version`:** Created with `3.12.8`.
3. **`backend/app/services/ocr_service.py`:** Updated OCR wrapper to support `rapidocr` v3 (`from rapidocr import RapidOCR`, reading `.txts`) while keeping backwards compatibility with `rapidocr-onnxruntime` and `pytesseract`.
4. **`backend/scripts/prefetch_media_model.py` & `backend/app/services/media_analyzer.py`:**
   - Added build-time prefetch + `InferenceSession` verification script (`python -m scripts.prefetch_media_model`).
   - Added `MIN_ONNX_BYTES = 50_000_000` integrity threshold and `.part` temp-file cleanup on interrupted downloads.
   - Adjusted ONNX intra-op thread count (`min(4, max(1, os.cpu_count() or 2))`) for 1–2 vCPU cloud containers.
5. **`render.yaml` & `README.md`:** Updated `buildCommand`, added `PYTHON_VERSION: "3.12.8"` and all `MEDIA_*` environment variables (keeping `FRONTEND_ORIGIN` `sync: false`), and updated README documentation.

---

## 3. Exact Render Configuration

- **Service Type:** Web Service (`python`)
- **Root Directory:** `backend`
- **Build Command:**
  ```bash
  pip install --upgrade pip && pip install -r requirements.txt && python -m scripts.prefetch_media_model
  ```
- **Start Command:**
  ```bash
  uvicorn app.main:app --host 0.0.0.0 --port $PORT
  ```
- **Health Check Path:** `/api/health`

---

## 4. Environment Variables

| Variable | Render Value / Default | Purpose |
|---|---|---|
| `PYTHON_VERSION` | `3.12.8` | Pins Python runtime on Render. |
| `APP_ENV` | `production` | Disables `/docs` and `/redoc` in production. |
| `FRONTEND_ORIGIN` | *(Set in Render after Vercel deploy)* | Comma-separated allowed CORS origin(s), e.g., `https://payrakshak-ai.vercel.app`. |
| `MAX_TEXT_LENGTH` | `10000` | Max message text characters. |
| `MAX_URL_LENGTH` | `2048` | Max URL characters. |
| `MAX_UPLOAD_MB` | `5` | Max payment screenshot upload size (MB). |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-IP rate limit via `slowapi`. |
| `OCR_ENGINE` | `auto` | Uses `rapidocr` automatically on Linux when Tesseract is absent. |
| `MEDIA_MODEL_ENABLED` | `true` | Enables ONNX deepfake analysis (`false` returns HTTP `503`). |
| `MEDIA_MODEL_DIR` | `.model_cache/community_forensics_vit` | Cached model directory (relative to `backend/`). |
| `MEDIA_MODEL_AUTO_DOWNLOAD` | `true` | Fallback runtime download if cache directory is cleared or pointed to a fresh mount. |
| `MAX_MEDIA_IMAGE_MB` | `10` | Max media image upload size (MB). |
| `MAX_MEDIA_VIDEO_MB` | `25` | Max media video upload size (MB). |
| `MAX_VIDEO_FRAMES` | `8` | Max sampled keyframes per video. |

---

## 5. Model Caching Strategy & Memory Requirements

- **Selected Strategy — Build-Time Slug Caching (with Persistent Disk Option):**
  - Running `python -m scripts.prefetch_media_model` inside `buildCommand` downloads and validates `model.onnx` (`87,442,080` bytes) into `backend/.model_cache/community_forensics_vit/` during the Render build step.
  - Files created inside `rootDir` during `buildCommand` are baked into Render's immutable deploy image, so restarts and Free/Starter sleep/wake cycles **do not** re-download weights from Hugging Face.
  - If you later attach a Render Persistent Disk (e.g., `/var/data/models`), set `MEDIA_MODEL_DIR=/var/data/models`; `media_analyzer.py` will cache there once on first run.
- **Memory Requirements:**
  - Base FastAPI + OpenCV headless + Pillow: ~120–180 MB
  - `rapidocr` v3 (3 bundled ONNX models): ~150–200 MB when loaded
  - `CommunityForensics-DeepfakeDet-ViT` (`83.4 MiB` FP32 ONNX + 384×384 inference/video frames): ~200–300 MB when loaded
  - **Recommendation:** Provision **Render Standard (2 GB RAM)** (or >= 1 GB RAM) for reliable concurrent OCR + video deepfake operation.

---

## 6. Production Validation Results (Executed Locally)

- `pip list`: Verified only `opencv-python-headless 4.14.0.94`, `rapidocr 3.10.1`, and `onnxruntime 1.32.0` (no conflicting `opencv-python`).
- `python -m scripts.prefetch_media_model`: Succeeded (`bytes=87442080, input=pixel_values, providers=['CPUExecutionProvider']`).
- `pytest backend/tests -v`: **36/36 passed** (`6.07s`).
- Live `uvicorn` (`APP_ENV=production`): Verified `GET /api/health` (`200`, `environment='production'`, `ocr_engine='rapidocr'`, `media_analysis=True`), `/docs` disabled (`404`), OCR screenshot extraction (`200`), real ONNX image inference (`200`), real ONNX video frame inference (`200`, 5 frames), and message/URL endpoints (`200`).

---

## 7. Remaining Limitations

- Not deployed to Render yet (waiting for live deployment step and post-Vercel `FRONTEND_ORIGIN`).
- Local validation ran on Windows Python `3.13.2`; Render will run Linux Python `3.12.8` per `backend/.python-version` and `PYTHON_VERSION`.
- On Render's 512 MB Free tier, concurrent OCR + ViT inference may still encounter memory pressure.
