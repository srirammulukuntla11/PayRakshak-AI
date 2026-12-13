# PayRakshak AI

**Your AI-Powered Digital Fraud Prevention Companion**

PayRakshak AI is an explainable, stateless web application for digital-fraud risk assessment. It helps everyday users, students, senior citizens, gig workers, and small merchants inspect suspicious messages, web links, payment screenshots, and digital media before acting—surfacing concrete warning indicators, plain-language explanations, safety next steps, and transparent limitations.

> **Decision-Support Notice:** PayRakshak AI is not a bank, payment processor, transaction-verification service, or guarantee against fraud. A low-risk output never proves that a message, URL, screenshot, image, or video is authentic or safe.

---

## Live Demo & Important Links

| Resource | URL |
|---|---|
| **Live Frontend (Vercel)** | https://pay-rakshak-ai.vercel.app/ |
| **Backend API (Render)** | https://payrakshak-ai-backend.onrender.com |
| **Backend Health Check** | https://payrakshak-ai-backend.onrender.com/api/health |
| **GitHub Repository** | https://github.com/srirammulukuntla11/PayRakshak-AI |

> **Live Deployment Status Notice:** The backend is hosted on Render's Free tier (512 MB RAM). While the backend health-check endpoint (`/api/health`) confirms the service is reachable, a passing health check does not establish feature-level reliability across all live checkers. In particular, memory-intensive endpoints (payment screenshot OCR and image/video deepfake inference) have experienced out-of-memory restarts or request timeouts in the live 512 MB deployment, and live end-to-end feature verification across all deployed routes remains limited. See [Limitations and Known Issues](#limitations-and-known-issues) for details.

---

## Project Overview

Digital fraud increasingly combines social engineering, deceptive URLs, forged payment receipts, and synthetic media. Many people—especially first-time digital-payment users and small merchants—do not know which warning signs to inspect under pressure.

PayRakshak AI brings five focused checks into one clean, accessible interface:

1. **Scam Message Checker** (`POST /api/analyze/message`)
2. **Suspicious URL Checker** (`POST /api/analyze/url`)
3. **Payment Screenshot Inspector** (`POST /api/analyze/payment-screenshot`)
4. **Image Deepfake Detection** (`POST /api/analyze/media`)
5. **Video Deepfake Detection** (`POST /api/analyze/media`)

Every checker returns a unified, explainable assessment (`low`, `medium`, `high`, or `unable_to_assess`), lists the exact indicators that fired, distinguishes heuristic rules from neural model outputs, and states clear caveats.

---

## Problem Statement

- **Social Engineering & Impersonation:** Fraudsters send urgent SMS, WhatsApp, and email messages impersonating banks, utilities, couriers, or government agencies to extract OTPs, UPI PINs, or remote-access permissions.
- **Phishing Links:** Malicious links disguise their true host using `@` user-info tricks, literal IP addresses, Punycode (`xn--`) homographs, URL shorteners, and stacked subdomains.
- **Fake Payment Screenshots:** Small merchants and individuals often rely on buyer-shared payment screenshots without realizing screenshots can be altered or represent pending/failed transfers.
- **Synthetic Media & Deepfakes:** AI-generated portraits and manipulated videos complicate trust verification during impersonation scams and misinformation attempts.

---

## Our Solution

PayRakshak AI acts as a **pause-and-verify companion**:

- **Explainable over Opaque:** Every score is paired with named indicators, severity tags, recommended safety actions, and explicit limitations—never just a bare risk badge.
- **Safety-First Processing:** URLs are inspected strictly offline as strings without ever being visited or resolved; uploaded files are validated by magic bytes and image/video decoders, assigned generated UUID temporary filenames, and removed in `finally` cleanup blocks.
- **Honest Confidence Handling:** Rule-based scores are labeled as `heuristic`, transformer scores are labeled as `model` (not calibrated probabilities), and borderline model outputs (`35–59`) return `unable_to_assess` rather than forcing a binary guess.
- **Stateless Privacy:** Submitted messages, URLs, screenshots, and media files are not stored in any database by default and are never written to application logs.

---

## Key Features

### 1. Scam Message Checker
- Inspects plain text up to `MAX_TEXT_LENGTH` (default `10,000` characters) using 8 configurable, weighted rule categories:
  - Credential or remote-access requests (OTP, UPI PIN, ATM PIN, CVV, password, AnyDesk/TeamViewer/QuickSupport)
  - Payment demand or UPI collect-request pressure
  - Account threat or suspension claims (KYC expiry, SIM/utility disconnection, legal threats)
  - Unexpected prize, lottery, or reward lures
  - Urgency or countdown pressure
  - Institutional or support impersonation cues
  - Shortened links or unverified phone/WhatsApp/Telegram redirection
  - Secrecy instructions or unrealistic return promises
- Guards against treating a single minor keyword as proof of high risk.

### 2. Suspicious URL Checker
- Accepts `http://` and `https://` URLs up to `MAX_URL_LENGTH` (default `2,048` characters) and parses them strictly offline with Python's `urllib.parse` and `ipaddress`.
- **Never fetches, resolves via DNS, crawls, or executes** submitted URLs.
- Checks for unencrypted `http://`, `@` user-info masking, literal IPv4/IPv6 hosts, Punycode (`xn--`) / non-ASCII IDN domains, non-standard ports, known URL shorteners, complex subdomain depth/hyphenation (accounting for two-part public suffixes such as `.org.in` and `.co.uk`), commonly abused TLDs, excessive URL length, and percent-encoded/nested redirect patterns.
- Explicitly states when no structural warnings are found that **absence of indicators does not prove a website is safe**.

### 3. Payment Screenshot Inspector
- Accepts PNG, JPEG, and WEBP images up to `MAX_UPLOAD_MB` (default `5 MB`), validating streaming file size, magic bytes, and Pillow pixel decoding (`Image.MAX_IMAGE_PIXELS = 25,000,000`).
- Runs real OCR via `rapidocr` (v3 ONNX Runtime, Apache-2.0) or `pytesseract` when system Tesseract is configured; returns HTTP `503` (`status: "unavailable"`) if no OCR engine is available rather than simulating OCR text.
- Conservatively extracts visible amounts, UTR/transaction reference IDs, UPI/VPA IDs, date/time mentions, and status wording (`Paid`/`Successful` vs. `Pending`/`Failed`/`Reversed`).
- Compares an optional user-supplied `expected_amount` only when an amount is reliably extracted from OCR text.
- Prominently displays the mandatory warning: **“A screenshot is not proof of payment. Verify the transaction in your official bank/payment app or account statement.”**

### 4. Image Deepfake Detection
- Accepts PNG, JPEG, and WEBP images up to `MAX_MEDIA_IMAGE_MB` (default `10 MB`).
- Uses the MIT-licensed [`buildborderless/CommunityForensics-DeepfakeDet-ViT`](https://huggingface.co/buildborderless/CommunityForensics-DeepfakeDet-ViT) ONNX FP32 model (`384×384` CLIP-normalized patches) on CPU via ONNX Runtime.
- Runs OpenCV Haar Cascade frontal face detection (`haarcascade_frontalface_default.xml`):
  - When frontal faces are detected (up to the 3 largest faces), padded face crops are inspected separately from the full frame so localized facial manipulation cues are distinguished from general full-frame AI-generation cues.
  - When no frontal faces are detected, clearly labels the scope as full-frame synthetic analysis only.
- Surfaces `unable_to_assess` when scores fall in the ambiguous decision boundary (`35–59`).

### 5. Video Deepfake Detection
- Accepts MP4, MOV, WEBM, and AVI containers up to `MAX_MEDIA_VIDEO_MB` (default `25 MB`), validated by container magic bytes (`ftyp`, EBML, `RIFF....AVI `) and OpenCV `cv2.VideoCapture` frame decoding.
- Samples up to `MAX_VIDEO_FRAMES` (default `8`) evenly spaced keyframes across the video.
- Runs face detection + full-frame and primary-face ONNX inference on each sampled frame, reporting per-frame scores (`frame_assessments`), `mean_frame_score`, `peak_frame_score`, and an aggregated video assessment (`unable_to_assess` if scores are borderline or mixed across frames).

---

## How It Works

1. **Choose a Checker:** Select Message Checker, URL Checker, Payment Screenshot Inspector, or Media Checker from the responsive navigation bar or Home page.
2. **Client Validation & Upload:** The React frontend validates basic input bounds, prevents duplicate submissions, and preserves user input if a recoverable network/server error occurs.
3. **Stateless Backend Analysis:** FastAPI validates payloads, checks streaming byte caps and magic bytes for uploads, processes text/URL/OCR/ONNX inference in isolation, and removes any temporary files in `finally` blocks.
4. **Explainable Result Rendering:** A shared `RiskResult` component displays the risk label with text and icon (never color alone), score label (`Heuristic Score` or `Model Score`, explicitly marked *not probability*), detected indicators, next steps, and limitations.

---

## Technology Stack

| Layer | Technologies Used (Verified from Source) |
|---|---|
| **Frontend** | React 19 (`react`, `react-dom`), Vite 6 (`vite`, `@vitejs/plugin-react`), Tailwind CSS v4 (`tailwindcss`, `@tailwindcss/vite`), React Router v7 (`react-router-dom`), Lucide Icons (`lucide-react`), ESLint v9 |
| **Backend API** | Python (`3.12.8` pinned for Render; verified locally on `3.13.2`), FastAPI, Uvicorn (`uvicorn[standard]`), Pydantic v2, `pydantic-settings`, `python-multipart`, SlowAPI (`slowapi`), `httpx` |
| **OCR Engine** | `rapidocr` v3 (`>=3.0.0,<4.0.0`, Apache-2.0, bundled PP-OCR ONNX models) and optional `pytesseract` (`>=0.3.13`) |
| **Computer Vision & Image/Video Processing** | Pillow (`>=11.0.0`), `opencv-python-headless` (`>=4.8.0,<5.0.0`), NumPy (`>=1.26.0,<3.0.0`) |
| **ML Inference Runtime & Model** | `onnxruntime` (`>=1.18.0`, `CPUExecutionProvider`), `buildborderless/CommunityForensics-DeepfakeDet-ViT` (`onnx/model.onnx`, MIT License) |
| **Database / Storage** | None (stateless processing; ephemeral `/tmp/payrakshak_uploads` deleted in `finally` blocks) |
| **Testing** | `pytest` (`>=8.3.0`) + `httpx` / FastAPI `TestClient`, ESLint, Vite production build |
| **Hosting** | Vercel (Frontend) + Render (Backend) |

---

## System Architecture

```mermaid
flowchart LR
    User["User Browser (Desktop / Mobile)"] --> Vercel["React + Vite + Tailwind CSS (Vercel)"]
    Vercel -->|"HTTPS JSON / Multipart API"| FastAPI["FastAPI Backend + SlowAPI + CORS (Render)"]

    FastAPI --> Msg["Message Analyzer (Rule-Based Heuristics)"]
    FastAPI --> Url["URL Analyzer (Offline urllib.parse - No Network Calls)"]
    FastAPI --> Ocr["Screenshot Inspector (Pillow + RapidOCR / Tesseract)"]
    FastAPI --> Media["Media Analyzer (OpenCV Haar + ONNX Runtime ViT-Small)"]

    Ocr --> Temp["Ephemeral Temp Dir (/tmp/payrakshak_uploads)"]
    Media --> Temp
    Temp -->|"Deleted in finally block"| Cleanup["Zero Persistent Storage"]
    Media --> ModelCache["ONNX Model Cache (.model_cache/community_forensics_vit)"]
```

---

## Project Structure

```text
PayRakshak-AI/
├── .gitignore
├── ANTIGRAVITY_BUILD_PROMPT.md
├── BACKEND_DEPLOYMENT_CHECKLIST.md
├── DEEPFAKE_MODEL_RESEARCH.md
├── IMPLEMENTATION.md
├── LICENSE
├── PROJECT_PROGRESS.md
├── README.md
├── SRS.md
├── render.yaml
├── backend/
│   ├── .env.example
│   ├── .python-version
│   ├── requirements.txt
│   ├── scripts/
│   │   ├── __init__.py
│   │   └── prefetch_media_model.py
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes/
│   │   │       ├── __init__.py
│   │   │       ├── health.py
│   │   │       ├── media.py
│   │   │       ├── message.py
│   │   │       ├── payment_screenshot.py
│   │   │       └── url.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   └── rate_limit.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── analysis.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── media_analyzer.py
│   │   │   ├── message_analyzer.py
│   │   │   ├── ocr_service.py
│   │   │   ├── payment_analyzer.py
│   │   │   └── url_analyzer.py
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── cleanup.py
│   │       └── file_validation.py
│   └── tests/
│       ├── conftest.py
│       ├── test_file_validation.py
│       ├── test_health.py
│       ├── test_media.py
│       ├── test_message.py
│       ├── test_payment_screenshot.py
│       ├── test_security_and_logging.py
│       └── test_url.py
└── frontend/
    ├── .env.example
    ├── .gitignore
    ├── eslint.config.js
    ├── index.html
    ├── package.json
    ├── package-lock.json
    ├── vercel.json
    ├── vite.config.js
    ├── public/
    │   └── favicon.svg
    └── src/
        ├── App.jsx
        ├── index.css
        ├── main.jsx
        ├── components/
        │   ├── CheckerCard.jsx
        │   ├── ErrorMessage.jsx
        │   ├── Footer.jsx
        │   ├── LoadingState.jsx
        │   ├── Navbar.jsx
        │   └── RiskResult.jsx
        ├── pages/
        │   ├── Home.jsx
        │   ├── MediaChecker.jsx
        │   ├── MessageChecker.jsx
        │   ├── PaymentScreenshotChecker.jsx
        │   ├── SafetyGuide.jsx
        │   └── UrlChecker.jsx
        └── services/
            └── api.js
```

---

## Installation and Local Setup

### Prerequisites
- **Python:** 3.11+ (pinned to `3.12.8` on Render via `backend/.python-version`; verified locally on Python `3.13.2`)
- **Node.js & npm:** Node.js 18+ and npm (verified locally with Node `v24.11.0` / npm `11.6.1`)
- **Hardware:** Runs on CPU without an NVIDIA GPU; 16 GB RAM recommended locally if running both RapidOCR and the ViT ONNX model together.

### 1. Clone the Repository

```bash
git clone https://github.com/srirammulukuntla11/PayRakshak-AI.git
cd PayRakshak-AI
```

### 2. Backend Setup

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python -m scripts.prefetch_media_model
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**macOS / Linux (bash):**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
python -m scripts.prefetch_media_model
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend API runs at `http://127.0.0.1:8000` (health check: `http://127.0.0.1:8000/api/health`).

### 3. Frontend Setup

Open a **separate terminal at the repository root (`PayRakshak-AI/`)** while keeping the backend server running in the first terminal, then run:

**Windows (PowerShell):**
```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

**macOS / Linux (bash):**
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```

The Vite development server runs at `http://localhost:5173` and proxies `/api/*` requests to `http://127.0.0.1:8000` when `VITE_API_BASE_URL` is blank.

### 4. Running Local Tests & Checks

**Backend tests (from the repository root):**
```powershell
# Windows (PowerShell)
.\backend\.venv\Scripts\python.exe -m pytest backend/tests -v
```

```bash
# macOS / Linux (bash)
./backend/.venv/bin/python -m pytest backend/tests -v
```

**Frontend lint and production build (from `frontend/`):**
```bash
cd frontend
npm run lint
npm run build
```

---

## Backend Configuration and Environment Variables

Defined in `backend/app/core/config.py` and documented in `backend/.env.example`:

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Runtime mode (`development` or `production`; disables `/docs` and `/redoc` in `production`). |
| `APP_NAME` | `PayRakshak AI` | Service display name returned by `/api/health`. |
| `FRONTEND_ORIGIN` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated list of allowed CORS origins. |
| `MAX_TEXT_LENGTH` | `10000` | Maximum message text length (`100–50000`). |
| `MAX_URL_LENGTH` | `2048` | Maximum URL length (`128–8192`). |
| `MAX_UPLOAD_MB` | `5` | Maximum payment screenshot size in MB (`1–20`). |
| `RATE_LIMIT_PER_MINUTE` | `60` | Per-IP rate limit on analysis routes (`5–1000`). |
| `OCR_ENGINE` | `auto` | OCR selector: `auto`, `tesseract`, `rapidocr`, or `none`. |
| `TESSERACT_CMD` | *(empty)* | Optional explicit path to `tesseract` binary when using Tesseract OCR. |
| `MEDIA_MODEL_ENABLED` | `true` | Enables ONNX media analysis (`false` returns HTTP `503`). |
| `MEDIA_MODEL_DIR` | `.model_cache/community_forensics_vit` | Directory for cached ONNX weights/config (relative to `backend/` unless absolute). |
| `MEDIA_MODEL_AUTO_DOWNLOAD` | `true` | Downloads MIT-licensed weights from Hugging Face if absent locally. |
| `MAX_MEDIA_IMAGE_MB` | `10` | Maximum media image size in MB (`1–25`). |
| `MAX_MEDIA_VIDEO_MB` | `25` | Maximum media video size in MB (`1–100`). |
| `MAX_VIDEO_FRAMES` | `8` | Maximum evenly spaced keyframes sampled per video (`1–24`). |

---

## Frontend Configuration and Environment Variables

Defined in `frontend/.env.example` and consumed in `frontend/src/services/api.js`:

| Variable | Default | Description |
|---|---|---|
| `VITE_API_BASE_URL` | *(empty)* | Deployed backend base URL (e.g., `https://payrakshak-ai-backend.onrender.com`). Leave blank during local dev to use Vite's `/api` proxy (`frontend/vite.config.js`). |

---

## API Endpoints

All analysis routes share the normalized `AnalysisResponse` and `ErrorResponse` contracts defined in `backend/app/schemas/analysis.py`.

| Method | Endpoint | Request Format | Status Codes | Purpose |
|---|---|---|---|---|
| `GET` | `/api/health` | None | `200` | Returns service status, limits, OCR readiness, and media model metadata. |
| `POST` | `/api/analyze/message` | JSON `{"text": "..."}` | `200`, `413`, `422`, `429` | Rule-based heuristic scam message analysis. |
| `POST` | `/api/analyze/url` | JSON `{"url": "https://..."}` | `200`, `413`, `422`, `429` | Offline structural URL inspection (`http`/`https` only). |
| `POST` | `/api/analyze/payment-screenshot` | `multipart/form-data` (`file`, optional `expected_amount`) | `200`, `413`, `415`, `422`, `429`, `503` | Image validation, OCR extraction, and conservative payment heuristics. |
| `POST` | `/api/analyze/media` | `multipart/form-data` (`file`) | `200`, `413`, `415`, `422`, `429`, `503` | Image/video ONNX deepfake & synthetic-media inspection. |

### Normalized `AnalysisResponse` Structure

```json
{
  "status": "completed",
  "analysis_type": "message",
  "risk_level": "high",
  "risk_score": 80,
  "score_type": "heuristic",
  "summary": "Multiple or severe scam warning indicators were detected...",
  "indicators": [
    {
      "code": "credential_or_remote_access_request",
      "label": "Credential or remote-access request",
      "description": "The message asks for sensitive credentials...",
      "severity": "high"
    }
  ],
  "recommendations": [
    "Never share OTPs, UPI PINs, passwords, or install remote-access apps..."
  ],
  "limitations": [
    "This is a rule-based heuristic assessment..."
  ],
  "metadata": {}
}
```

### Normalized `ErrorResponse` Structure

```json
{
  "status": "error",
  "code": "INVALID_INPUT",
  "message": "Please enter a message to analyze.",
  "details": null
}
```

---

## AI / ML Model Information

### Image & Video Deepfake Detection
- **Model:** [`buildborderless/CommunityForensics-DeepfakeDet-ViT`](https://huggingface.co/buildborderless/CommunityForensics-DeepfakeDet-ViT) (`onnx/model.onnx`, FP32, `87,442,080` bytes / ~83.4 MiB)
- **Authors & Paper:** Jeongsoo Park and Andrew Owens (University of Michigan), *Community Forensics: Using Thousands of Generators to Train Fake Image Detectors* (CVPR 2025, `arXiv:2411.04125`); Hugging Face & corrected ONNX packaging by Borderless / Ethix R&D.
- **License:** MIT License.
- **Architecture & Preprocessing:** ViT-Small (`vit_small_patch16_384.augreg_in21k_ft_in1k`), shortest edge resized to `440` px (bicubic), center-cropped to `384×384`, CLIP-normalized (`mean=[0.48145466, 0.4578275, 0.40821073]`, `std=[0.26862954, 0.26130258, 0.27577711]`), single-logit sigmoid output scaled `0–100`.
- **Face Detection:** OpenCV Haar Cascade (`haarcascade_frontalface_default.xml`, bundled with `opencv-python-headless`) isolates up to 3 frontal face crops (images) or primary face crop per sampled keyframe (videos) alongside full-frame inference.
- **Score Mapping:**
  - `0–34`: `low` (low synthetic/manipulation indicators; not proof of authenticity)
  - `35–59`: `unable_to_assess` (inconclusive / borderline confidence)
  - `60–74`: `medium` (moderate synthetic/manipulation indicators)
  - `75–100`: `high` (strong synthetic/manipulation indicators)
- Additional candidate comparisons are documented in [DEEPFAKE_MODEL_RESEARCH.md](DEEPFAKE_MODEL_RESEARCH.md).

### Payment Screenshot OCR
- **Primary Engine:** `rapidocr` (`>=3.0.0,<4.0.0`, Apache-2.0) running bundled PP-OCR ONNX models (`ch_ppocr_mobile_v2.0_cls_mobile.onnx`, `PP-OCRv6_det_small.onnx`, `PP-OCRv6_rec_small.onnx`) on `onnxruntime`.
- **Optional Engine:** `pytesseract` (`>=0.3.13`) when a local `tesseract` binary is available or configured via `TESSERACT_CMD`.

---

## Security and Privacy Considerations

- **No Persistent User Data:** PayRakshak AI runs without a database; submitted text, URLs, screenshots, and media are never persisted across requests.
- **Privacy-Safe Request Logging:** `privacy_safe_request_logger` in `backend/app/main.py` logs only HTTP method, route path, response status code, and duration—never request bodies, query strings, URLs, or uploaded contents.
- **Zero Outbound URL Requests:** The URL analyzer uses `urllib.parse.urlsplit` and `ipaddress` only; it never resolves DNS or connects to user-submitted links.
- **Upload Hardening & Cleanup:**
  - Streaming byte-limit checks reject oversized files early (`413`).
  - Magic-byte headers plus Pillow image decoding (`MAX_IMAGE_PIXELS = 25,000,000`) and OpenCV container decoding reject disguised or corrupted files (`415` / `422`).
  - Uploads are saved only under generated UUID filenames in the OS temporary directory (`payrakshak_uploads`) and removed in `finally` blocks across all paths.
- **CORS, Rate Limiting & Production Docs:** CORS is restricted to configured `FRONTEND_ORIGIN` origins (`allow_credentials=False`), routes enforce per-IP rate limiting via `slowapi`, and `/docs` + `/redoc` are disabled when `APP_ENV=production`.

---

## Limitations and Known Issues

- **Render Free Tier 512 MB RAM Limit:** The deployed backend runs on Render's Free plan (512 MB RAM).
- **Live Memory-Limit Restarts & Timeouts:** The live Render deployment has experienced out-of-memory restarts during screenshot OCR and ONNX media inference. As a result, payment screenshot OCR and image/video deepfake analysis may currently time out or fail in the live deployment even though they pass local testing.
- **Model Scores Are Not Probabilities:** Deepfake model scores (`0–100`) are non-calibrated spatial transformer outputs, not statistical probabilities or definitive proof that media is real or fake. Detection can fail on unfamiliar manipulation techniques or heavy social-media re-compression.
- **Video Sampling & Audio Exclusion:** Video inspection analyzes up to `MAX_VIDEO_FRAMES` (default `8`) evenly spaced keyframes rather than every frame, and does not inspect audio tracks, voice cloning, or temporal lip-sync dynamics.
- **Frontal Face Detection Scope & Inconsistent Face Counts:** Face-region isolation uses OpenCV frontal Haar Cascades (`haarcascade_frontalface_default.xml`), which can miss side profiles or occluded faces. In addition, manual testing observed inconsistent Haar Cascade face-detection counts, including incorrect counts for an image containing one clearly visible frontal face. This behavior requires further investigation and retesting.
- **Screenshots Never Prove Payment:** OCR inspection checks visible text heuristically and cannot verify bank settlement, UPI clearing, or detect every edited screenshot.
- **Heuristic Message & URL Checks:** Message and URL checks are rule-based decision-support aids; absence of detected indicators never guarantees that a message or website is safe.

---

## Deployment Information

- **Frontend (Vercel):** Deployed at https://pay-rakshak-ai.vercel.app/ from `frontend/` (`frontend/vercel.json` handles SPA routing rewrites; configured with `VITE_API_BASE_URL=https://payrakshak-ai-backend.onrender.com`).
- **Backend (Render):** Deployed at https://payrakshak-ai-backend.onrender.com from `backend/` using `render.yaml`:
  - **Python Version:** `3.12.8` (`backend/.python-version` & `PYTHON_VERSION`)
  - **Build Command:** `pip install --upgrade pip && pip install -r requirements.txt && python -m scripts.prefetch_media_model`
  - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
  - **Health Check Path:** `/api/health`
  - **CORS:** Configured via `FRONTEND_ORIGIN` for the Vercel domain.
- Additional backend deployment notes and memory sizing guidance are available in [BACKEND_DEPLOYMENT_CHECKLIST.md](BACKEND_DEPLOYMENT_CHECKLIST.md).

---

## Future Improvements

- Upgrade backend hosting to a `>= 1–2 GB` RAM instance (or separate OCR and media inference into dedicated worker services) to eliminate 512 MB OOM restarts on Render.
- Add evaluated, calibrated datasets and benchmark suites for multilingual scam messages (including regional Indian languages) and screenshot layout tampering.
- Add optional temporal and audio-track deepfake detection models once suitably licensed, evaluated, and resource-budgeted.
- Evaluate optional privacy-preserving, user-consented local browser history with explicit clear/delete controls.

---

## Contributing

Contributions that improve rule accuracy, add reproducible evaluation datasets, reduce backend memory footprint, or enhance accessibility are welcome:

1. Fork the repository and create a feature branch from `main`.
2. Keep changes focused and preserve existing privacy and honesty guardrails (no fabricated model scores or unverified accuracy claims).
3. Run `pytest backend/tests -v`, `npm run lint`, and `npm run build` before opening a pull request.

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

- Pretrained deepfake detection model weights (`buildborderless/CommunityForensics-DeepfakeDet-ViT`) are used under their upstream **MIT License**.
- `rapidocr` models and toolkit are used under their upstream **Apache-2.0 License**.
