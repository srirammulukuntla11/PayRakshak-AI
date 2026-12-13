# PayRakshak AI — Software Requirements Specification (SRS)

**Project title:** PayRakshak AI  
**Tagline:** Your AI-Powered Digital Fraud Prevention Companion  
**Document version:** 1.0  
**Status:** Initial build specification  
**Product type:** Web-based, AI-assisted digital fraud risk assessment platform

---

## 1. Project Overview

PayRakshak AI is a web application that helps people assess suspicious digital content before they trust a message, open a link, or act on a payment-related request.

The platform accepts user-submitted text, URLs, and payment screenshots. It analyses available signals and presents an understandable risk assessment with reasons and recommended next steps.

The product is a **decision-support tool**, not a bank, payment processor, law-enforcement system, or guarantee against fraud.

### 1.1 Problem Statement

People encounter phishing links, impersonation messages, fake payment confirmations, and manipulated digital media. They may not know which warning signs to check before acting.

PayRakshak AI aims to make an initial assessment easier by combining multiple analysis methods in one understandable interface.

### 1.2 Product Goals

1. Provide a simple place to check suspicious messages and URLs.
2. Identify visible warning signs in payment screenshots without claiming to verify an actual bank transaction.
3. Provide explainable results instead of only a risk label.
4. Give practical safety steps appropriate to the submitted content.
5. Make the interface usable for students, everyday digital-payment users, senior citizens, gig workers, and small businesses.

### 1.3 Non-Goals

The initial release will not:
- Initiate, receive, reverse, or monitor payments.
- Connect to a user's bank account, UPI app, SMS inbox, email inbox, or contacts.
- Confirm whether money has reached a bank account.
- Guarantee that a message, URL, image, or video is genuine or fraudulent.
- Identify a person in an image/video or attribute media to a specific creator.
- Replace official bank, payment-app, law-enforcement, or cybercrime reporting channels.
- Claim production-grade deepfake detection without a validated model and evaluation.

---

## 2. Users and Use Cases

### 2.1 Intended Users

- Students and first-time digital-payment users.
- Individuals receiving suspicious messages or links.
- Senior citizens who want clear, simple explanations.
- Gig workers and small merchants who receive payment confirmations.
- General users who want an initial risk check before taking action.

### 2.2 Primary User Stories

| ID | User story | Acceptance outcome |
|---|---|---|
| US-01 | As a user, I want to paste a suspicious message so I can see warning signs. | The app accepts text and returns a structured assessment or a clear error. |
| US-02 | As a user, I want to check a URL before opening it. | The app validates the URL and explains detectable URL/domain signals. |
| US-03 | As a merchant, I want to upload a payment screenshot to inspect it. | The app extracts available text and flags inconsistencies; it clearly says this is not bank verification. |
| US-04 | As a user, I want to understand why something is risky. | Each result includes evidence/reasons and confidence/limitations where available. |
| US-05 | As a user, I want practical next steps. | The result includes safe, relevant actions without asking the user to click suspicious links. |
| US-06 | As a user, I want to check media for possible manipulation. | If this feature is enabled, the app returns a cautious, model-supported assessment and limitations. |
| US-07 | As a user, I want my submitted content handled safely. | The app does not expose submissions publicly and avoids retaining uploaded content by default. |

---

## 3. Scope and Release Plan

### 3.1 MVP — Required

1. **Scam message analysis**
   - Text input.
   - Detect suspicious language and patterns such as urgency, threats, impersonation, requests for OTP/PIN/password, prize claims, payment pressure, and suspicious contact instructions.
   - Return a risk category, score, reasons, and recommended actions.
   - Use a transparent baseline/rule-based detector initially; an ML classifier may be added only when its dataset and evaluation are documented.

2. **URL safety analysis**
   - URL input and safe parsing.
   - Check structural signals such as IP-address host, unusual URL length, deceptive subdomain patterns, suspicious use of `@`, punycode, and risky schemes.
   - Optional reputation lookup may be added only through a documented provider and configured API key.
   - Do not visit or execute the submitted URL from the backend.
   - Do not claim a URL is safe merely because no warning signal was found.

3. **Payment screenshot inspection**
   - Image upload with file type and size validation.
   - OCR text extraction.
   - Heuristic checks for missing/contradictory transaction details, unusual status wording, mismatched amounts if a user-entered expected amount is provided, and visible editing/layout anomalies only where implemented.
   - Explain that screenshot inspection cannot confirm settlement or prove a screenshot is genuine.

4. **Explainable result interface**
   - Risk label: Low / Medium / High / Unable to assess.
   - Numeric score only if a documented scoring method is implemented.
   - Reasons, detected indicators, limitations, and recommended next steps.
   - Avoid presenting a score as a calibrated probability unless validated as such.

5. **Safety guidance**
   - Do not share OTP, UPI PIN, passwords, or remote-access permissions.
   - Verify payment in the official bank/payment app or account statement, not from a screenshot.
   - Contact the bank/payment provider through its official app or published contact details.
   - In India, users may be directed to official cybercrime reporting resources; links must be verified and maintained.

### 3.2 Conditional / Later Release

6. **Image/video manipulation assessment**
   - Only enable when a suitable model or analysis method is integrated and its provenance, intended inputs, limitations, and evaluation are documented.
   - Return “possible manipulation indicators” rather than a definitive genuine/fake verdict.
   - If no validated model is available, show the feature as “coming soon” or provide a clearly labelled limited demo; do not simulate a detection result.

7. **History**
   - Optional user-controlled history only after a privacy design is approved.
   - MVP should avoid storing raw submitted content by default.

### 3.3 Out of Scope for MVP

- Automatic monitoring of messages, calls, SMS, email, or payment notifications.
- Real-time bank/UPI transaction verification.
- Browser extension or mobile application.
- User accounts unless required by deployment constraints.
- Automatic reporting to authorities.

---

## 4. Functional Requirements

### FR-01: Landing and Navigation
- The application shall provide a clear landing page explaining what PayRakshak AI does.
- Users shall be able to navigate to each available checker.
- Unimplemented features shall be visibly marked as unavailable or coming soon.

### FR-02: Scam Message Checker
- The system shall accept plain text within a configurable maximum length.
- The system shall reject empty or oversized input with a useful message.
- The analysis shall return:
  - assessment category;
  - risk score, if a documented scoring method exists;
  - detected indicators;
  - plain-language explanation;
  - recommended next steps;
  - limitations.
- The system shall not describe a heuristic result as a definitive fraud determination.

### FR-03: URL Checker
- The system shall accept only valid HTTP/HTTPS URLs for analysis.
- The system shall parse the URL without navigating to it.
- The system shall identify configured structural indicators.
- The system shall safely handle malformed URLs, internationalized domains, IP hosts, and unusually long inputs.
- The response shall state that absence of detected indicators does not establish safety.

### FR-04: Payment Screenshot Checker
- The system shall accept supported image formats only, with a configurable upload size limit.
- The system shall extract text using an OCR component.
- The system shall show extracted fields only when they can be identified reliably.
- The system shall flag missing or conflicting visible details where supported.
- The result shall prominently state: **“A screenshot is not proof of payment. Verify the transaction in your official bank/payment app or account statement.”**
- The system shall not claim that OCR confirms payment settlement.

### FR-05: Media Assessment
- The system shall expose this feature only when a real analysis component is configured.
- The response shall identify the model/method and its limitations where feasible.
- The system shall allow an “Unable to assess” result.
- The system shall not claim certainty or identity attribution.

### FR-06: Result Presentation
- Every completed analysis shall show the type of check, assessment, reasons, limitations, and next steps.
- The UI shall distinguish “High risk” from “Unable to assess.”
- The UI shall not use colour as the only signal; labels and icons/text must also communicate status.
- Results shall be readable on mobile and desktop.

### FR-07: Errors and Availability
- The system shall show a helpful error when the API is unavailable or an analysis fails.
- The UI shall preserve user input after recoverable errors where practical.
- The backend shall return consistent error structures without stack traces or secrets.

---

## 5. Non-Functional Requirements

### NFR-01: Usability
- Use plain language and short explanations.
- Provide responsive layouts for mobile, tablet, and desktop.
- Use accessible contrast, keyboard navigation, visible focus states, and semantic labels.

### NFR-02: Performance
- Text and URL checks should normally complete within a few seconds under ordinary deployment conditions.
- Image processing may take longer; show a loading state and enforce request timeouts.
- Do not promise a latency target until measured in the deployed environment.

### NFR-03: Security
- Validate and limit all user input.
- Restrict image MIME types and file sizes; inspect actual file content rather than trusting only the extension.
- Generate safe temporary filenames; do not use user-provided paths.
- Do not execute uploaded files or visit submitted URLs.
- Keep API keys and secrets in environment variables.
- Configure CORS for the deployed frontend origin.
- Add request size limits, rate limiting, and safe error handling.
- Avoid logging raw messages, URLs containing sensitive tokens, or uploaded image contents.

### NFR-04: Privacy
- Do not require personal information for basic checks.
- Do not persist raw submitted content by default.
- Delete temporary uploaded files after processing, including on error paths.
- Explain any third-party service usage before sending content to it.
- If persistent history is added later, obtain explicit consent and provide deletion controls.

### NFR-05: Maintainability
- Separate UI, API routes, analysis services, schemas, and configuration.
- Use typed request/response models and clear interfaces.
- Keep detection rules configurable and documented.
- Include unit tests for core analysis logic and API validation.

### NFR-06: Explainability and Honesty
- Every risk indicator shown to the user must correspond to an implemented check.
- Do not invent model confidence, accuracy, datasets, or benchmark results.
- Clearly label heuristic analysis, experimental model output, and unavailable features.

---

## 6. Risk Assessment Model

### 6.1 Output Categories

- **Low:** Few or no configured warning indicators were detected. This does not mean the content is safe.
- **Medium:** One or more warning indicators were detected; user should verify independently.
- **High:** Multiple or severe warning indicators were detected; user should not proceed without independent verification.
- **Unable to assess:** Input is unsupported, analysis failed, or evidence is insufficient.

### 6.2 Scoring Principles

- The MVP may use a transparent weighted rule system.
- Weights and thresholds must be stored in configuration and documented.
- A numeric score must be labelled as a heuristic risk score, not a probability.
- The UI must display the reasons contributing to the assessment.
- Scores must not be described as validated until evaluated against a suitable labelled dataset.

---

## 7. Proposed Technical Architecture

### 7.1 Technology Stack

| Layer | Proposed technology |
|---|---|
| Frontend | React + Vite + Tailwind CSS |
| Backend | Python + FastAPI |
| Validation | Pydantic |
| Text analysis | Python rules/baseline NLP; optional trained model later |
| URL analysis | Python standard URL parsing + documented heuristics |
| Screenshot OCR | Tesseract or another documented OCR engine |
| Database | MongoDB Atlas only if a real persistence requirement is introduced |
| Deployment | Vercel (frontend) + Render (backend) |

**MVP storage decision:** MongoDB is not required for stateless analysis. Do not add a database merely for appearance. If history or user accounts become necessary, document the data model, consent, retention, and deletion policy first.

### 7.2 High-Level Flow

1. User selects a checker and submits content.
2. Frontend validates basic input and sends it to the relevant API endpoint.
3. FastAPI validates the request and applies limits.
4. The corresponding analysis service processes the input.
5. A normalised result is returned with indicators, explanation, limitations, and next steps.
6. Frontend renders the result in a consistent result component.
7. Temporary files are cleaned up.

### 7.3 Suggested API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Health check |
| POST | `/api/analyze/message` | Analyse suspicious text |
| POST | `/api/analyze/url` | Analyse URL structure |
| POST | `/api/analyze/payment-screenshot` | OCR and screenshot heuristics |
| POST | `/api/analyze/media` | Conditional media analysis; return 501/unavailable until implemented |

Use a consistent response structure, for example:

```json
{
  "status": "completed",
  "analysis_type": "message",
  "risk_level": "medium",
  "risk_score": 58,
  "score_type": "heuristic",
  "summary": "The message contains multiple warning signs.",
  "indicators": [
    {
      "code": "urgency_pressure",
      "label": "Urgency pressure",
      "description": "The message pressures the recipient to act immediately.",
      "severity": "medium"
    }
  ],
  "recommendations": [
    "Do not share OTPs, PINs, or passwords.",
    "Verify the request using an independently obtained official contact."
  ],
  "limitations": [
    "This is an automated assessment, not a definitive fraud determination."
  ]
}
```

The example is a schema illustration, not a claim about actual detection performance. Use `null` or omit `risk_score` if no scoring method is implemented.

---

## 8. UI / UX Requirements

### 8.1 Visual Direction
- Clean, trustworthy, modern, light interface.
- White or very light neutral background.
- Navy/blue and restrained teal accents; red/amber/green only for meaningful risk status.
- Strong typography hierarchy, readable font sizes, generous spacing.
- Avoid neon, excessive gradients, glassmorphism, clutter, and decorative AI imagery.
- Use consistent cards, form controls, result panels, and responsive navigation.

### 8.2 Suggested Pages
1. **Home:** Product purpose, clear call to action, available checkers, safety disclaimer.
2. **Message Checker:** Text area, analyse action, result panel.
3. **URL Checker:** URL input, analyse action, detected signals and caveat.
4. **Payment Screenshot Checker:** Upload, optional expected amount field, OCR output, warning panel.
5. **Media Checker:** Available only when implemented; otherwise clearly marked “Coming soon.”
6. **About / Safety:** What the system can and cannot do, privacy approach, safe verification steps.

### 8.3 Accessibility
- All form fields must have labels.
- Status must be communicated with text, not colour alone.
- Support keyboard navigation and visible focus.
- Use appropriate alt text and accessible error messages.

---

## 9. Testing and Acceptance Criteria

### 9.1 Required Tests
- Empty and oversized text inputs.
- Normal, suspicious, malformed, and very long URLs.
- URLs containing user-info syntax, IP hosts, punycode, and non-HTTP schemes.
- Valid and invalid image uploads, oversized files, corrupted images, and OCR failures.
- API unavailable, timeout, and internal exception paths.
- Mobile and desktop layouts.
- Temporary-file cleanup.
- CORS and environment-variable configuration.

### 9.2 MVP Acceptance Criteria
The MVP is ready for a demo when:
1. The frontend and backend start using documented commands.
2. Message analysis returns structured, explainable output.
3. URL analysis runs without visiting the submitted URL.
4. Screenshot upload performs OCR or returns a clear supported failure; the result never claims bank settlement verification.
5. Unsupported media analysis is clearly labelled unavailable rather than faked.
6. All pages are responsive and readable.
7. Core backend tests pass.
8. No API keys or secrets are committed.
9. The README documents setup, configuration, limitations, and deployment.
10. No fabricated accuracy, dataset, or performance claims appear in the UI or documentation.

---

## 10. Deployment and Configuration

### 10.1 Environment Variables
Use an `.env.example` with placeholders only. Possible variables:

```env
# Backend
APP_ENV=development
FRONTEND_ORIGIN=http://localhost:5173
MAX_TEXT_LENGTH=10000
MAX_UPLOAD_MB=5

# Optional external reputation/model providers, only if integrated
# REPUTATION_API_KEY=
# MODEL_API_KEY=
```

Do not commit real `.env` files or API keys.

### 10.2 Deployment
- Deploy the React frontend to Vercel.
- Deploy FastAPI to Render or an equivalent Python host.
- Configure the frontend API base URL using a Vite environment variable.
- Configure backend CORS to allow only the deployed frontend origin(s).
- Verify health check, upload limits, timeouts, and logs after deployment.

---

## 11. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| False positives or false negatives | Explain indicators and limitations; allow “Unable to assess”; evaluate before making performance claims. |
| Fake payment screenshot mistaken as proof | Prominent warning that only official bank/payment records confirm settlement. |
| Deepfake feature overclaims | Keep disabled until a real, evaluated model is integrated; use probabilistic wording. |
| Malicious uploads | MIME/content validation, size limits, temporary storage, cleanup, no execution. |
| Sensitive data exposure | Stateless processing by default, no raw-content logs, secrets in environment variables. |
| External API unavailable | Graceful fallback and clear unavailable state; never fabricate a result. |

---

## 12. Future Enhancements

- Validated ML models for message classification.
- Reputation provider integration for URL/domain checks.
- Better screenshot tampering analysis supported by a documented evaluation set.
- Carefully evaluated image/video manipulation models.
- User-controlled analysis history with consent and deletion.
- Additional language support, including Telugu and English, after testing.
- Browser/mobile integrations with explicit user permission.

---

## 13. Final Product Principle

**PayRakshak AI should help users pause, understand warning signs, and verify independently. It must never create false confidence.**
