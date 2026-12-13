# PayRakshak AI — Implementation Plan

**Version:** 1.0  
**Purpose:** Build sequence, technical structure, testing strategy, and delivery checklist.

---

## 1. Implementation Strategy

Build a working, honest MVP first. Do not attempt every proposed AI feature at once.

### MVP priority
1. Project foundation and responsive UI.
2. FastAPI backend and consistent response contract.
3. Scam message analysis using explainable baseline rules.
4. URL structural analysis without opening the URL.
5. Payment screenshot OCR and limited heuristics.
6. Integration, tests, security checks, documentation, deployment.
7. Media manipulation analysis only after a real model and evaluation method are selected.

**Important:** A feature is complete only when its actual implementation, validation, tests, and limitations are present. A decorative screen or hard-coded sample result does not count as a working feature.

---

## 2. Repository Structure

Use a clear monorepo structure:

```text
PayRakshak-AI/
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   │   ├── Navbar.jsx
│   │   │   ├── Footer.jsx
│   │   │   ├── CheckerCard.jsx
│   │   │   ├── RiskResult.jsx
│   │   │   ├── LoadingState.jsx
│   │   │   └── ErrorMessage.jsx
│   │   ├── pages/
│   │   │   ├── Home.jsx
│   │   │   ├── MessageChecker.jsx
│   │   │   ├── UrlChecker.jsx
│   │   │   ├── PaymentScreenshotChecker.jsx
│   │   │   ├── MediaChecker.jsx
│   │   │   └── SafetyGuide.jsx
│   │   ├── services/
│   │   │   └── api.js
│   │   ├── utils/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   ├── .env.example
│   └── package.json
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   └── config.py
│   │   ├── api/
│   │   │   └── routes/
│   │   │       ├── health.py
│   │   │       ├── message.py
│   │   │       ├── url.py
│   │   │       ├── payment_screenshot.py
│   │   │       └── media.py
│   │   ├── schemas/
│   │   │   └── analysis.py
│   │   ├── services/
│   │   │   ├── message_analyzer.py
│   │   │   ├── url_analyzer.py
│   │   │   ├── ocr_service.py
│   │   │   ├── payment_analyzer.py
│   │   │   └── media_analyzer.py
│   │   └── utils/
│   │       ├── file_validation.py
│   │       └── cleanup.py
│   ├── tests/
│   │   ├── test_health.py
│   │   ├── test_message.py
│   │   ├── test_url.py
│   │   ├── test_payment_screenshot.py
│   │   └── test_file_validation.py
│   ├── requirements.txt
│   └── .env.example
├── docs/
│   ├── SRS.md
│   └── IMPLEMENTATION.md
├── .gitignore
└── README.md
```

The exact filenames may be adjusted to match the existing repository, but preserve the separation of concerns.

---

## 3. Phase-by-Phase Build

### Phase 0 — Inspect and Plan
- Inspect the current repository before changing files.
- Identify existing code, dependencies, routes, and deployment configuration.
- Reuse working code where appropriate.
- Do not overwrite unrelated files.
- Create a concise implementation checklist and record assumptions.

**Exit criteria:** Existing project state is understood and the planned structure is agreed.

### Phase 1 — Foundation
**Backend**
- Create FastAPI application.
- Add `/api/health`.
- Add configuration loaded from environment variables.
- Add CORS for the local frontend origin and later the deployed origin.
- Add Pydantic request/response schemas.
- Add consistent error handling.

**Frontend**
- Create React + Vite application.
- Configure Tailwind CSS using the version-compatible setup.
- Add routing and shared layout.
- Create reusable navigation, footer, checker card, loading, error, and result components.
- Use a clean, light, professional visual system.

**Exit criteria:** Frontend and backend start locally; health check works; all routes render.

### Phase 2 — Shared Analysis Contract
Create one normalised response model used by every checker.

Suggested fields:
- `status`: completed / unavailable / error.
- `analysis_type`: message / url / payment_screenshot / media.
- `risk_level`: low / medium / high / unable_to_assess.
- `risk_score`: optional integer; nullable if no score is calculated.
- `score_type`: heuristic / model / null.
- `summary`: plain-language explanation.
- `indicators`: array of code, label, description, severity.
- `recommendations`: array of safe next steps.
- `limitations`: array of caveats.

Do not return internal stack traces or secret values to the browser.

**Exit criteria:** All API routes use the same response contract.

### Phase 3 — Scam Message Analyzer
Implement a transparent baseline, not a pretend trained AI model.

Potential indicators:
- urgency or countdown pressure;
- threats or account suspension claims;
- requests for OTP, UPI PIN, password, or remote access;
- prize/lottery claims;
- impersonation language;
- payment demands or unusual payment instructions;
- suspicious shortened links or contact redirection.

Implementation notes:
- Normalise text carefully while preserving the original for display only on the client.
- Use documented phrase/pattern rules and configurable weights.
- Avoid treating a single keyword as proof of fraud.
- Return the exact indicators that contributed to the result.
- Add benign and suspicious test examples.
- If the score is heuristic, label it as such.

**Exit criteria:** Tests cover expected indicators, benign text, empty text, and maximum input length.

### Phase 4 — URL Analyzer
- Parse URLs with safe standard-library parsing.
- Accept only `http` and `https`.
- Check for structural indicators such as:
  - IP address used as host;
  - unusually long URL;
  - suspicious `@` user-info usage;
  - punycode/IDN indicator;
  - excessive or deceptive subdomain structure;
  - suspicious port or scheme.
- Do not use `requests`, a browser, or any crawler to open the submitted URL.
- Do not resolve or fetch the destination in the MVP.
- Do not label a URL “safe”; say “No configured warning indicators detected” where appropriate.
- Add tests for malformed, normal, suspicious, IP-host, punycode, and non-HTTP URLs.

**Exit criteria:** URL checks are deterministic, explainable, and never navigate to the submitted destination.

### Phase 5 — Payment Screenshot OCR
- Support a limited set of raster formats such as PNG and JPEG.
- Validate file size, detected MIME type, and image decoding.
- Store uploads in a temporary directory with generated filenames.
- Run OCR through a dedicated service wrapper.
- Extract visible text; identify fields only when the extraction is sufficiently clear.
- Add conservative checks for missing or conflicting transaction details.
- If the user enters an expected amount, compare it with a reliably extracted amount; otherwise do not infer a mismatch.
- Do not claim to detect all edited screenshots.
- Clean up temporary files in `finally` blocks, including OCR failure cases.
- Show the mandatory payment verification warning in the result.

If OCR dependencies are unavailable in the deployment environment, return a clear unavailable/error result. Do not substitute hard-coded OCR output.

**Exit criteria:** Valid upload, invalid upload, corrupted image, oversized image, OCR success/failure, and cleanup are tested.

### Phase 6 — Media Analysis Integration
Do not build a fake deepfake detector.

Documented integration details are recorded in `DEEPFAKE_MODEL_RESEARCH.md`:
1. **Selected model:** `buildborderless/CommunityForensics-DeepfakeDet-ViT` (`onnx/model.onnx`, FP32, MIT License, CVPR 2025 arXiv:2411.04125) executed on CPU via `onnxruntime`, paired with OpenCV Haar face detection (`haarcascade_frontalface_default.xml`) and keyframe sampling.
2. **Supported file types & limits:** Images (PNG, JPEG, WEBP up to `MAX_MEDIA_IMAGE_MB`, default 10 MB) and Videos (MP4, MOV, WEBM, AVI up to `MAX_MEDIA_VIDEO_MB`, default 25 MB, sampling up to `MAX_VIDEO_FRAMES=8` keyframes).
3. **Hardware/runtime requirements:** CPU-only execution via ONNX Runtime (~0.37 s load, ~0.18 s per 384×384 image on local Windows CPU), 87.4 MB model file, recommended 1 GB+ RAM when combined with OCR.
4. **Dataset provenance & licensing:** CommunityForensics (2.7M samples across 4,803 generators); MIT License.
5. **Evaluation & honesty:** Model scores (0–100) are labeled as non-calibrated model outputs (`score_type="model"`), ambiguous scores (`35–59`) return `unable_to_assess` (inconclusive), and face-region manipulation is distinguished from full-frame AI generation.
6. **Fallback:** If `MEDIA_MODEL_ENABLED=false` or weights/runtime are unavailable, `POST /api/analyze/media` returns HTTP `503` with a structured `unavailable` response rather than fabricating classifications.

**Exit criteria:** Feature is implemented with reproducible CPU ONNX inference, upload hardening, tests, and documented limitations.

### Phase 7 — Frontend Integration
For each checker:
- Validate inputs before submission.
- Disable duplicate submission while loading.
- Show progress/loading feedback.
- Call the correct API route.
- Render the shared result component.
- Handle network/API errors.
- Preserve the user's input after recoverable failures.
- Add clear reset/try-again actions.
- Keep warning and limitation text visible.

### Phase 8 — Quality and Security
- Run backend unit tests.
- Run frontend lint/build checks.
- Check CORS configuration.
- Check file size/type validation.
- Confirm no URL is fetched by the backend.
- Confirm temporary uploads are deleted.
- Confirm raw user content is not written to logs.
- Confirm `.env` is ignored by Git.
- Scan the UI and README for unsupported claims such as “100% accurate,” “guaranteed protection,” or “bank verified.”
- Test mobile and desktop screen sizes.
- Inspect browser console and backend logs.

### Phase 9 — Documentation and Deployment
- Write README with project overview, architecture, prerequisites, local setup, environment variables, API endpoints, tests, limitations, and deployment.
- Add `.env.example` files with placeholders only.
- Deploy backend to Render and frontend to Vercel.
- Configure frontend API base URL and backend CORS.
- Test the live health endpoint and each live checker.
- Record only actual test outcomes; do not invent metrics.

---

## 4. Frontend UX Specification

### Home page
- Clear headline and concise explanation.
- Main actions: Check a message, Check a URL, Inspect a payment screenshot.
- Media analysis shown as coming soon unless implemented.
- Short “How it works” section.
- Prominent safety disclaimer.

### Checker pages
Each page should include:
- Page title and one-sentence explanation.
- Input control with limits/help text.
- Primary analyse button.
- Loading state.
- Error state.
- Result panel.
- Relevant safety reminder.

### Result panel
Show:
1. Risk label and textual status.
2. Short summary.
3. Detected indicators with explanations.
4. Recommended actions.
5. Limitations.
6. A clear reminder to verify independently.

Never use colour alone to indicate risk.

### Visual style
- Light theme, white/off-white surfaces.
- Navy/blue base with restrained teal accents.
- Large readable headings and body text.
- Consistent spacing and alignment.
- Avoid dark/neon/glowing/overly decorative AI-themed design.
- Responsive layouts and accessible focus states.

---

## 5. API Contract Examples

### Message request
```json
{
  "text": "Your account will be blocked. Share your OTP immediately."
}
```

### URL request
```json
{
  "url": "https://example.com/login"
}
```

### Screenshot request
`multipart/form-data`:
- `file`: image file.
- `expected_amount`: optional user-entered amount.

### Error response
```json
{
  "status": "error",
  "code": "INVALID_INPUT",
  "message": "Please provide a valid input."
}
```

The examples are contract illustrations. Do not hard-code these sample results as the application's analysis output.

---

## 6. Definition of Done

A feature is complete only when:
- Its UI is connected to a real backend endpoint.
- Input validation is implemented on both appropriate layers.
- The analysis logic is real and documented.
- Success, failure, and edge cases are handled.
- Tests cover the core logic.
- The output explains its indicators and limitations.
- No false claims or fabricated model outputs are present.

The MVP is complete when message analysis, URL analysis, and screenshot OCR are integrated and tested; media analysis is honestly marked unavailable if not implemented; setup and deployment documentation are complete.

---

## 7. Final Build Order

**Do not skip ahead.**

1. Inspect repository.
2. Build backend/frontend foundation.
3. Define shared API response schema.
4. Implement message checker.
5. Implement URL checker.
6. Implement screenshot OCR.
7. Integrate UI and results.
8. Add tests and security checks.
9. Complete README and deployment.
10. Revisit media analysis only with a real model and evaluation plan.
