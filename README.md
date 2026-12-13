# PayRakshak AI

**Tagline:** Your AI-Powered Digital Fraud Prevention Companion

PayRakshak AI is a web-based, explainable digital-fraud risk assessment platform. It helps users inspect suspicious messages, web links (URLs), and payment screenshots before taking action, returning transparent warning indicators, plain-language explanations, safety recommendations, and clear limitations.

> **Important Notice:** PayRakshak AI is a **decision-support tool**, not a bank, payment processor, transaction-verification service, or guarantee against fraud. A low-risk result does not prove content is legitimate, and a payment screenshot never proves bank settlement.

---

## Features Implemented

1. **Scam Message Checker (`POST /api/analyze/message`)**
   - Inspects plain text (up to `MAX_TEXT_LENGTH`, default 10,000 characters) using a transparent, configurable rule-based heuristic engine (`0–100` heuristic score, explicitly labeled as non-probabilistic).
   - Detects urgency/countdown pressure, OTP/UPI PIN/password/remote-access requests, account suspension threats, impersonation cues, prize/lottery lures, payment/collect-request pressure, and shortened/redirect links.
   - Avoids treating a single minor keyword as proof of fraud.

2. **URL Structural Checker (`POST /api/analyze/url`)**
   - Accepts `http://` and `https://` URLs only and parses them strictly offline via Python's standard library (`urllib.parse`, `ipaddress`).
   - **Never visits, resolves, crawls, or executes** submitted URLs.
   - Detects unencrypted `http://`, `@` user-info masking, literal IPv4/IPv6 hosts, Punycode (`xn--`)/IDN domains, non-standard ports, URL shorteners, complex subdomains/hyphenation, suspicious TLDs, excessive length, and nested redirect/encoding patterns.
   - Explicitly states that absence of warning indicators does not establish safety.

3. **Payment Screenshot Inspector (`POST /api/analyze/payment-screenshot`)**
   - Validates uploaded files by streaming size limits (`MAX_UPLOAD_MB`, default 5 MB), inspecting file magic bytes, and decoding images safely with Pillow (accepts PNG, JPEG, WEBP only; guards against decompression bombs).
   - Stores uploads only under generated UUID temporary filenames and removes them in `finally` blocks on all success and failure paths.
   - Extracts visible text via a real OCR wrapper (`tesseract` via `pytesseract`, or `rapidocr-onnxruntime` when installed; returns a structured HTTP `503` `unavailable` response if no OCR engine is available in the runtime).
   - Conservatively checks extracted text for pending/failed status wording, missing UTR/transaction reference, missing status/timestamp, multiple amounts, and mismatch against an optional user-entered `expected_amount`.
   - Always displays the mandatory notice: **“A screenshot is not proof of payment. Verify the transaction in your official bank/payment app or account statement.”**

4. **Image & Video Deepfake Checker (`POST /api/analyze/media`)**
   - Uses the MIT-licensed [`buildborderless/CommunityForensics-DeepfakeDet-ViT`](https://huggingface.co/buildborderless/CommunityForensics-DeepfakeDet-ViT) (`onnx/model.onnx`, FP32, ~83.4 MiB, CVPR 2025 arXiv:2411.04125) running natively on CPU via ONNX Runtime (`CPUExecutionProvider`).
   - Validates images (PNG, JPEG, WEBP up to `MAX_MEDIA_IMAGE_MB`, default 10 MB) and videos (MP4, MOV, WEBM, AVI up to `MAX_MEDIA_VIDEO_MB`, default 25 MB) via magic bytes, Pillow/OpenCV decoding, and `finally` temp-file cleanup.
   - Uses OpenCV Haar Cascade face detection (`haarcascade_frontalface_default.xml`) to inspect detected face crops separately from full-frame synthetic cues, distinguishing localized face manipulation from general AI-generated imagery.
   - Samples up to `MAX_VIDEO_FRAMES` (default 8) evenly spaced keyframes per video and returns both per-frame and aggregated assessments.
   - Surfaces `unable_to_assess` when model output falls in the inconclusive boundary (`35–59`), and clearly labels scores as non-calibrated model signals rather than proof of authenticity or tampering. See [DEEPFAKE_MODEL_RESEARCH.md](DEEPFAKE_MODEL_RESEARCH.md).

5. **Responsive Web UI & Safety Guide**
   - Light, high-contrast accessible interface built with React, Vite, and Tailwind CSS.
   - Never relies on color alone to indicate risk (`High Risk`, `Medium Risk`, `Low Risk Signals`, `Unable to Assess` always include labels and icons).

---

## Technology Stack

- **Frontend:** React 19, Vite 6, Tailwind CSS v4, React Router v7, Lucide Icons
- **Backend:** Python 3.11+ (Render pinned to `3.12.8`), FastAPI, Pydantic v2, pydantic-settings, SlowAPI, Pillow, `opencv-python-headless` (`<5.0.0`), ONNX Runtime (`CPUExecutionProvider`), NumPy
- **Deepfake Model:** `buildborderless/CommunityForensics-DeepfakeDet-ViT` (`onnx/model.onnx`, MIT License) + OpenCV Haar face detection
- **OCR Engines Supported:** Tesseract (`pytesseract` + system `tesseract` binary) or `rapidocr` (ONNX Runtime)
- **Testing & Linting:** `pytest` + `httpx` (backend), ESLint + Vite production build (frontend)
- **Database:** None in MVP (stateless processing; raw submissions are not persisted)

---

## Repository Structure

```text
PayRakshak-AI/
├── backend/
│   ├── app/
│   │   ├── api/routes/          # health, message, url, payment_screenshot, media
│   │   ├── core/                # config (env settings), rate_limit
│   │   ├── schemas/             # shared Pydantic AnalysisResponse & ErrorResponse
│   │   ├── services/            # message_analyzer, url_analyzer, ocr_service, payment_analyzer, media_analyzer
│   │   ├── utils/               # file_validation (magic bytes + Pillow), cleanup
│   │   └── main.py              # FastAPI app, CORS, privacy-safe request logger, exception handlers
│   ├── tests/                   # pytest unit & integration tests
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # Navbar, Footer, CheckerCard, RiskResult, LoadingState, ErrorMessage
│   │   ├── pages/               # Home, MessageChecker, UrlChecker, PaymentScreenshotChecker, MediaChecker, SafetyGuide
│   │   ├── services/api.js      # Typed fetch wrapper with timeouts & error handling
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   ├── eslint.config.js
│   ├── package.json
│   ├── vercel.json
│   └── vite.config.js
├── .gitignore
├── render.yaml
├── SRS.md
├── IMPLEMENTATION.md
├── PROJECT_PROGRESS.md
└── README.md
```

---

## Prerequisites

- **Python:** 3.11 or newer (verified with Python 3.13.2)
- **Node.js & npm:** Node.js 18+ and npm (verified with Node v24.11.0 / npm 11.6.1)
- **OCR Support (for live screenshot text extraction):**
  - Either install the system **Tesseract OCR** binary (`tesseract` on `PATH` or set `TESSERACT_CMD`), **or** install `rapidocr` from `backend/requirements.txt`.
  - If neither OCR engine is available, `/api/analyze/payment-screenshot` returns an honest HTTP `503` `unavailable` response instead of fabricating OCR results.

---

## Local Setup & Execution

### 1. Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API will be available at `http://127.0.0.1:8000` (health check: `http://127.0.0.1:8000/api/health`).

### 2. Frontend Setup

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

The Vite dev server runs at `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000` when `VITE_API_BASE_URL` is blank.

---

## Environment Variables

### Backend (`backend/.env.example`)

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Environment name (`development` or `production`; disables `/docs` in production) |
| `APP_NAME` | `PayRakshak AI` | Service display name |
| `FRONTEND_ORIGIN` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed CORS origins |
| `MAX_TEXT_LENGTH` | `10000` | Maximum message character count |
| `MAX_URL_LENGTH` | `2048` | Maximum URL character count |
| `MAX_UPLOAD_MB` | `5` | Maximum screenshot file size in MB |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-IP rate limit on analysis routes |
| `OCR_ENGINE` | `auto` | OCR selection: `auto`, `tesseract`, `rapidocr`, or `none` |
| `TESSERACT_CMD` | *(empty)* | Optional explicit path to `tesseract` executable |
| `MEDIA_MODEL_ENABLED` | `true` | Enable or disable ONNX media deepfake inference (`false` returns HTTP `503`) |
| `MEDIA_MODEL_DIR` | `.model_cache/community_forensics_vit` | Directory storing cached ONNX model weights and config |
| `MEDIA_MODEL_AUTO_DOWNLOAD` | `true` | Auto-download MIT-licensed weights from Hugging Face if missing locally |
| `MAX_MEDIA_IMAGE_MB` | `10` | Maximum media image upload size in MB |
| `MAX_MEDIA_VIDEO_MB` | `25` | Maximum media video upload size in MB |
| `MAX_VIDEO_FRAMES` | `8` | Maximum evenly spaced keyframes sampled per video |

### Frontend (`frontend/.env.example`)

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | *(empty)* | Base URL of deployed FastAPI backend (leave empty for local Vite proxy) |

---

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service status, configured limits, and enabled capabilities |
| `POST` | `/api/analyze/message` | Rule-based scam message risk assessment |
| `POST` | `/api/analyze/url` | Offline structural URL inspection |
| `POST` | `/api/analyze/payment-screenshot` | Image upload validation, OCR text extraction, and conservative checks |
| `POST` | `/api/analyze/media` | Image & video ONNX deepfake analysis (or HTTP `503` if model unavailable) |

---

## Running Tests & Quality Checks

### Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Frontend Lint & Production Build

```powershell
cd frontend
npm run lint
npm run build
```

### Verification Summary (Local QA)

- **Backend tests (`pytest backend/tests -v`):** 36/36 passing (message rules, offline URL checks, upload magic-byte/Pillow/OpenCV validation & cleanup, live `rapidocr-onnxruntime` OCR extraction, live `CommunityForensics-DeepfakeDet-ViT` ONNX image/video inference & edge cases, CORS, privacy-safe logging, rate limiting).
- **Frontend checks (`npm run lint` & `npm run build`):** 0 ESLint errors/warnings; Vite production build succeeds.
- **Browser QA (headless Chromium via Playwright):** Verified Desktop (`1280x800`), Tablet (`768x1024`), and Mobile (`375x812`) layouts across all routes with zero horizontal overflow, verified image/video Media Checker previews and frame-table rendering, verified all checker workflows and safety disclaimers, and confirmed zero console/page errors on happy-path navigation.

---

## Security & Privacy Protections

- **No persistence by default:** Messages, URLs, and uploaded screenshots are processed in-memory / ephemeral temp storage and never saved to a database.
- **Privacy-safe logging:** Request middleware logs HTTP method, route path, status code, and duration only—never request bodies, query strings, URLs, or image contents.
- **No outbound URL requests:** URL analysis runs strictly on parsed components; no HTTP client, crawler, or DNS lookup runs against submitted links.
- **Upload hardening:** File size is checked while streaming; magic bytes and Pillow image decoding verify raster image validity (PNG/JPEG/WEBP) with decompression-bomb protection (`MAX_IMAGE_PIXELS`); opaque UUID filenames are generated; temporary files are removed in `finally` blocks.
- **CORS & Rate Limiting:** Restricted to configured `FRONTEND_ORIGIN` values and protected with per-IP rate limits (`slowapi`).

---

## Known Limitations

- Message and URL scores are deterministic rule-based heuristics, not calibrated ML probabilities.
- Absence of detected indicators never guarantees a message, link, or screenshot is safe.
- OCR accuracy depends on image clarity and available OCR engine; OCR cannot detect every edited screenshot or verify actual bank settlement.
- Media deepfake detection uses spatial transformer scores (not calibrated probabilities); it samples video keyframes without inspecting audio tracks, relies on frontal face detection for face-crop isolation, and can fail on unseen manipulation techniques or heavy social-media re-compression.
- Render free-tier instances (512 MB RAM) may experience memory pressure when running both `rapidocr-onnxruntime` and the 83.4 MiB ONNX ViT model simultaneously; 1 GB+ RAM (or local 16 GB RAM CPU) is recommended for full multi-modal operation, or set `MEDIA_MODEL_ENABLED=false` on constrained hosts.

---

## Deployment (Vercel + Render)

1. **Backend on Render:**
   - Use the included `render.yaml` (Python `3.12.8`, root directory `backend`, build command `pip install --upgrade pip && pip install -r requirements.txt && python -m scripts.prefetch_media_model`, start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
   - Set `APP_ENV=production` and `FRONTEND_ORIGIN=https://<your-vercel-domain>`.
2. **Frontend on Vercel:**
   - Import the repository with root directory `frontend` (`frontend/vercel.json` handles SPA routing).
   - Set `VITE_API_BASE_URL=https://<your-render-backend-domain>`.
   - Deploy and verify `/api/health` plus live checks in the UI.
