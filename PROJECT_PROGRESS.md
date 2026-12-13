# PayRakshak AI — Project Progress

This log tracks each implementation phase, files created/modified, tests executed, issues resolved, and current status.

---

## Phase 0 — Inspect and Plan
- **Status:** Completed
- **Summary:**
  - Read `SRS.md`, `IMPLEMENTATION.md`, and `ANTIGRAVITY_BUILD_PROMPT.md`.
  - Inspected workspace directory (only the three specification markdown files existed; no existing `frontend/` or `backend/` code).
  - Checked runtime environment: Python 3.13.2, Node.js v24.11.0, npm 11.6.1, Git 2.51.2.
  - Noted `tesseract` CLI binary was not pre-installed on Windows PATH; designed OCR service to support `pytesseract` (when Tesseract is installed) and `rapidocr-onnxruntime` (pure-pip ONNX OCR), with structured HTTP 503 unavailable fallback when neither engine is available.
- **Files Created:** `.gitignore`, `PROJECT_PROGRESS.md`.

---

## Phase 1 & Phase 2 — Foundation & Shared Analysis Contract
- **Status:** Completed
- **Features Implemented:**
  - FastAPI application (`backend/app/main.py`) with environment-based settings (`backend/app/core/config.py`), CORS restricted to `FRONTEND_ORIGIN`, SlowAPI rate limiting (`backend/app/core/rate_limit.py`), privacy-safe request logger, and structured `ErrorResponse` exception handlers.
  - `/api/health` endpoint reporting service readiness, configured limits, and capability flags (`backend/app/api/routes/health.py`).
  - Shared `AnalysisResponse`, `Indicator`, and `ErrorResponse` Pydantic schemas (`backend/app/schemas/analysis.py`).
  - React 19 + Vite 6 + Tailwind CSS v4 frontend foundation with `Navbar`, `Footer`, `CheckerCard`, `LoadingState`, `ErrorMessage`, and `RiskResult` reusable components.
- **Issues Resolved:**
  - `create-vite` v9.4.0 scaffolded a vanilla-ts template; removed template artifacts and configured React + Vite + Tailwind v4 with ESLint v9 flat config.
- **Tests Executed:** `backend/tests/test_health.py` (3/3 passed).

---

## Phase 3 — Scam Message Analyzer
- **Status:** Completed
- **Features Implemented:**
  - Transparent rule-based heuristic analyzer (`backend/app/services/message_analyzer.py`) with 8 documented rule categories, explicit weights, and multi-signal risk thresholds (`low`, `medium`, `high`).
  - Route `POST /api/analyze/message` with empty/whitespace rejection (`422`) and max-length enforcement (`413`).
- **Tests Executed:** `backend/tests/test_message.py` (5/5 passed).

---

## Phase 4 — URL Structural Analyzer
- **Status:** Completed
- **Features Implemented:**
  - Offline structural URL parser (`backend/app/services/url_analyzer.py`) accepting `http://` and `https://` only.
  - Inspects unencrypted HTTP, `@` user-info masking, IPv4/IPv6 hosts, Punycode/IDN, non-standard ports, URL shorteners, complex subdomains/hyphenation, suspicious TLDs, excessive length, and nested redirect/encoding patterns without ever making network or DNS requests.
- **Issues Resolved:**
  - Initial subdomain depth check flagged `www.npci.org.in` due to 2-part ccTLD `org.in`; updated logic to strip leading `www.` and account for common 2-level public suffixes (`.org.in`, `.co.in`, `.co.uk`, etc.).
- **Tests Executed:** `backend/tests/test_url.py` (7/7 passed), including monkeypatched `socket` and `urllib.request` verification confirming zero outbound network/DNS calls.

---

## Phase 5 — Payment Screenshot OCR & Inspection
- **Status:** Completed
- **Features Implemented:**
  - Upload validation (`backend/app/utils/file_validation.py`): streaming size cap, magic-byte inspection, Pillow `verify()` + pixel decode with `MAX_IMAGE_PIXELS` decompression-bomb guard, opaque UUID temporary filenames, and `finally` cleanup (`backend/app/utils/cleanup.py`).
  - OCR service wrapper (`backend/app/services/ocr_service.py`) supporting `tesseract` and `rapidocr-onnxruntime` (installed in `backend/.venv`), plus conservative payment analyzer (`backend/app/services/payment_analyzer.py`) with mandatory payment verification warning in every response.
- **Issues Resolved:**
  - Initial `_CURRENCY_AMOUNT_RE` regex matched `150` from `Rs. 1500.00` because `[0-9]{1,3}(?:,[0-9]{2,3})*` preceded `[0-9]+`; changed comma group repetition to `+` and added word boundaries for `rs`/`inr` so both `1500.00` and `25,000.50` parse accurately.
- **Tests Executed:** `backend/tests/test_file_validation.py` (5/5 passed) and `backend/tests/test_payment_screenshot.py` (7/7 passed, including real end-to-end `rapidocr-onnxruntime` extraction on rendered receipt PNG).

---

## Phase 6 — Media Analysis Gate
- **Status:** Completed
- **Features Implemented:**
  - `POST /api/analyze/media` returns HTTP `501` with structured `status="unavailable"` and `risk_level="unable_to_assess"` (`backend/app/services/media_analyzer.py`).
  - `frontend/src/pages/MediaChecker.jsx` renders “Coming Soon — Intentionally Disabled” with required integration criteria and live backend gate check.
- **Tests Executed:** `backend/tests/test_media.py` (1/1 passed).

---

## Phase 7 & Phase 8 — Frontend Integration, Quality & Security
- **Status:** Completed
- **Features Implemented:**
  - Connected `Home`, `MessageChecker`, `UrlChecker`, `PaymentScreenshotChecker`, `MediaChecker`, and `SafetyGuide` to backend APIs via `frontend/src/services/api.js`.
  - Added client validation, duplicate-submit prevention, input preservation on error, and non-color-only risk indicators.
  - Added security & privacy tests (`backend/tests/test_security_and_logging.py`, 2/2 passed) verifying raw user messages/URL tokens never appear in logs and HTTP 429 rate limiting returns normalized `ErrorResponse`.
  - Scanned frontend source and `README.md` for unsupported claims (`100% accurate`, `guaranteed protection`, `bank verified`) — zero matches found.

---

## Phase 9 — Documentation, Final Verification & Deployment Prep
- **Status:** Completed
- **Files Created:** `README.md`, `backend/.env.example`, `frontend/.env.example`, `frontend/vercel.json`, `render.yaml`.
- **Final Verification Results:**
  - `pytest backend/tests -v`: **30/30 passed** (3.24s)
  - `frontend` `npm run lint`: **0 errors, 0 warnings**
  - `frontend` `npm run build`: **succeeded** (`dist/` bundle built in 3.79s)
  - Live integration check against running Vite dev server (`http://127.0.0.1:5173`) proxying to FastAPI (`http://127.0.0.1:8000`): verified HTML serving, `/api/health`, `/api/analyze/message`, `/api/analyze/url`, `/api/analyze/payment-screenshot` (with live `rapidocr-onnxruntime`), `/api/analyze/media` (`501`), and privacy-safe backend logs.
- **Remaining Limitations / Environment Notes:**
  - Automated headless Chrome DevTools inspection via the `browser` subagent could not run because Google Chrome remote debugging (`DevToolsActivePort`) is not enabled in this Windows environment; live frontend serving and Vite-to-FastAPI proxy integration were verified directly via HTTP, and production build + ESLint passed cleanly.
  - Cloud deployment to Vercel and Render is configured (`frontend/vercel.json`, `render.yaml`), not live-deployed from this local machine without Vercel/Render account credentials.
  - Media/deepfake analysis remains intentionally disabled (`501 unavailable`) until a validated, licensed, evaluated model is integrated.

---

## Post-MVP Quality Assurance (QA)
- **Status:** Completed
- **Browser & Viewport Inspection:**
  - Ran automated headless Chromium (Playwright) inspection across **Desktop (`1280x800`)**, **Tablet (`768x1024`)**, and **Mobile (`375x812`)** for all 6 routes (`/`, `/message`, `/url`, `/payment-screenshot`, `/media`, `/safety-guide`) plus the 404 fallback route.
- **Issues Discovered & Fixed:**
  1. **Missing favicon causing `404` console error on `/`:** Added custom PayRakshak AI shield `frontend/public/favicon.svg`, linked it in `frontend/index.html`, and removed unused template `frontend/public/icons.svg`.
  2. **Literal Markdown backticks rendered in visible JSX text:** Replaced `` `/api/analyze/media` `` in `frontend/src/pages/MediaChecker.jsx` and `` `@` `` in `frontend/src/pages/SafetyGuide.jsx` with properly styled `<code>` elements.
  3. **Client-side validation error showed a "Try again" button:** Updated `frontend/src/components/ErrorMessage.jsx` so "Try again" only displays for recoverable API/network/timeout errors (`error.code`), while preserving "Dismiss" for validation prompts.
  4. **Screenshot upload UX & long-filename overflow guard:** Added real drag-and-drop support, file-extension fallback when browser omits `file.type`, and `min-w-0` / `break-all` wrapping in `frontend/src/pages/PaymentScreenshotChecker.jsx`.
  5. **OCR Date/Time field display:** Updated `frontend/src/components/RiskResult.jsx` to display `date_time_mentions` extracted by OCR when available.
- **Tests & Checks Executed After Final QA Fixes:**
  - Headless Chromium QA across Desktop/Tablet/Mobile: **0 horizontal overflows** (`scrollWidth === innerWidth` on all 6 routes and with long filenames + rendered results), **0 page errors**, **0 console errors on all happy-path flows** (intentional negative tests for disguised upload `415` and media gate `501` logged expected HTTP status responses and rendered clean UI alerts/states).
  - Verified scam vs. legitimate message checks, legitimate vs. suspicious URL checks (including offline caveat), valid/mismatched/invalid screenshot OCR checks (including mandatory payment verification warning), mobile hamburger navigation, 404 page navigation, and media gate `Unable to Assess` state.
  - `pytest backend/tests -v`: **30/30 passed** (4.19s).
  - `frontend` `npm run lint`: **0 errors, 0 warnings**.
  - `frontend` `npm run build`: **succeeded** (`dist/` built in 3.43s).
- **Remaining Limitations:**
  - Not deployed to Vercel/Render yet (per instruction).
  - Media/deepfake detection remains intentionally disabled (`501 unavailable`).

---

## Image & Video Deepfake Detection Integration
- **Status:** Completed
- **Phase 1 (Model Research & Selection):**
  - Researched 5 candidates (`buildborderless/CommunityForensics-DeepfakeDet-ViT`, `onnx-community/Deep-Fake-Detector-v2-Model-ONNX`, `hamzenium/ViT-Deepfake-Classifier`, `dima806/deepfake_vs_real_image_detection`, `Wvolf/ViT_Deepfake_Detection`).
  - Selected `buildborderless/CommunityForensics-DeepfakeDet-ViT` (`onnx/model.onnx`, FP32, ~83.4 MiB, **MIT License**, CVPR 2025 arXiv:2411.04125) for CPU-only execution via ONNX Runtime (`CPUExecutionProvider`). Documented in `DEEPFAKE_MODEL_RESEARCH.md`.
- **Phase 2 (Backend Implementation):**
  - Extended `backend/app/utils/file_validation.py` with `validate_and_save_media` supporting PNG/JPEG/WEBP images and MP4/MOV/WEBM/AVI videos via magic-byte inspection, Pillow/OpenCV decoding, streaming size limits, UUID temp files, and `finally` cleanup.
  - Implemented `backend/app/services/media_analyzer.py` with exact CLIP/ViT-Small preprocessing (shortest edge 440, center-crop 384×384), ONNX Runtime CPU inference, OpenCV Haar face detection (`haarcascade_frontalface_default.xml`), multi-face crop inspection (separating face-region cues from full-frame AI generation cues), video keyframe sampling (`MAX_VIDEO_FRAMES=8`), inconclusive score band (`35–59` -> `unable_to_assess`), and `503` unavailable fallback.
  - Updated `POST /api/analyze/media` (`backend/app/api/routes/media.py`), `GET /api/health`, `backend/app/core/config.py`, `backend/.env.example`, and `backend/requirements.txt` (`opencv-python>=4.8.0,<5.0.0`).
- **Phase 3 & Phase 4 (Frontend & Honesty):**
  - Replaced the Media Checker placeholder in `frontend/src/pages/MediaChecker.jsx` with image + video upload, drag-and-drop, image/video preview, loading states, model license/limitations notices, and `RiskResult.jsx` media/frame-table breakdown.
  - Updated `frontend/src/components/Navbar.jsx`, `frontend/src/pages/Home.jsx`, `frontend/src/pages/SafetyGuide.jsx`, and `frontend/src/services/api.js`.
- **Issues Resolved:**
  - `opencv-python 5.1.0` removed `cv2.CascadeClassifier`; pinned `opencv-python>=4.8.0,<5.0.0` (`4.14.0.94`) in `backend/requirements.txt` and added defensive `hasattr` checks in `_detect_faces_rgb`.
- **Tests Executed:**
  - `pytest backend/tests -v`: **36/36 passed** (covering normal/manipulated/inconclusive images, normal/manipulated videos, zero-face videos, multiple faces, invalid/oversized/corrupted uploads, model unavailable/inference failure, and all original 29 regression tests).
  - `frontend` `npm run lint`: **0 errors, 0 warnings**.
  - `frontend` `npm run build`: **succeeded**.
  - Live headless Chromium Playwright E2E on `http://127.0.0.1:5174`: verified Home availability, image preview & live ONNX inference, video preview & per-frame breakdown table, zero mobile (`375x812`) overflow, invalid file alert, and zero console/page errors on happy-path flows.
- **Remaining Limitations:**
  - Spatial transformer model (`CommunityForensics-DeepfakeDet-ViT`) does not analyze audio tracks or temporal lip-sync dynamics; accuracy may degrade on unseen manipulation methods or heavy social-media compression.
  - Cloud deployment not executed yet.
