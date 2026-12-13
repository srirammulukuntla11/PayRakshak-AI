# Antigravity Build Prompt — PayRakshak AI

You are the lead full-stack engineer responsible for building **PayRakshak AI**, a reliable, explainable digital-fraud risk assessment web application.

## 1. First: Read the project documents

Before coding, read:
- `SRS.md`
- `IMPLEMENTATION.md`

Treat these documents as the source of truth for scope, requirements, architecture, safety constraints, and acceptance criteria.

If the repository already contains files, inspect them first. Reuse working code where appropriate. Do not delete, replace, or reorganise unrelated files without a clear reason.

## 2. Product definition

**Name:** PayRakshak AI  
**Tagline:** Your AI-Powered Digital Fraud Prevention Companion.

Build a web application that helps users assess suspicious:
1. Messages.
2. URLs.
3. Payment screenshots.

A media/deepfake checker may be displayed as “Coming soon” until a real model, supported inputs, evaluation, and limitations are documented.

This is a decision-support product. It is not a bank, payment processor, transaction-verification service, or guarantee against fraud.

## 3. Required technology

- Frontend: React + Vite + Tailwind CSS.
- Backend: Python + FastAPI.
- Validation: Pydantic.
- Message analysis: transparent Python baseline/rule-based analysis initially.
- URL analysis: safe URL parsing and explainable structural heuristics.
- Screenshot analysis: OCR through a real OCR dependency such as Tesseract, subject to environment support.
- Database: Do not add MongoDB unless a genuine persistence feature is implemented and privacy requirements are documented. The MVP can be stateless.
- Deployment target: Vercel frontend + Render backend.

Use compatible, stable package versions. Document any additional dependency and why it is needed.

## 4. Mandatory implementation rules

- Build working features, not just attractive mockup screens.
- Never hard-code sample analysis results and present them as live detection.
- Never invent AI models, datasets, accuracy, precision, recall, benchmarks, or test results.
- Never claim that a payment screenshot proves money was received.
- Never claim a URL is safe merely because no warning was found.
- Never claim definitive deepfake/genuine classification without a real, evaluated method.
- Never visit, crawl, or execute a URL submitted by a user.
- Never execute uploaded files.
- Validate all inputs and enforce request/upload limits.
- Use environment variables for secrets; commit only `.env.example` placeholders.
- Do not log raw user messages, sensitive URL tokens, or image contents.
- Delete temporary uploaded files after processing, including error paths.
- Do not store submitted content by default.
- Use consistent API response schemas and helpful error handling.
- Keep all claims in the UI and README aligned with what is actually implemented.

## 5. Build in this exact sequence

### Step 1 — Repository inspection
Inspect the project tree, existing code, package files, and deployment settings. Report what already exists and what needs to be created. Then proceed without waiting unless a genuine blocker requires a decision.

### Step 2 — Foundation
Create or complete:
- React/Vite frontend.
- FastAPI backend.
- Configuration via environment variables.
- CORS configuration.
- `/api/health` endpoint.
- Shared Pydantic request/response schemas.
- Consistent error responses.
- Reusable frontend layout, navigation, footer, loading, error, and result components.

Ensure the frontend and backend can both run locally using documented commands.

### Step 3 — Scam message checker
Implement a real, explainable baseline analyser. Check for indicators such as:
- urgency/countdown pressure;
- threats or account suspension language;
- OTP, UPI PIN, password, or remote-access requests;
- prize/lottery claims;
- impersonation language;
- payment pressure;
- unusual payment instructions or suspicious link/contact redirection.

Use configurable rules and weights. Do not treat a single word as proof of fraud. Return the exact indicators that fired, a clear explanation, recommendations, and limitations. Label any numeric score as heuristic, not probability.

Endpoint: `POST /api/analyze/message`

### Step 4 — URL checker
Implement safe URL parsing. Check relevant structural indicators such as:
- IP address as host;
- unusually long URL;
- suspicious `@` user-info syntax;
- punycode/IDN indicator;
- unusual or deceptive subdomain structure;
- suspicious scheme or port.

Only accept HTTP/HTTPS. Do not make network requests to the submitted URL, resolve it, crawl it, or open it. Explain that no detected warning signals does not prove a URL is safe.

Endpoint: `POST /api/analyze/url`

### Step 5 — Payment screenshot checker
Implement a real image upload and OCR flow:
- Accept supported raster image types only.
- Enforce a configurable upload-size limit.
- Validate actual image content and decoding, not only the filename extension.
- Use generated temporary filenames.
- Run a real OCR engine through a separate service module.
- Extract and display text/fields only when supported by the OCR output.
- Apply conservative checks for missing or conflicting visible details.
- Compare an amount only when the user supplies an expected amount and an amount is reliably extracted.
- Delete temporary files in `finally` cleanup paths.

Display this warning prominently in the UI and API result:
**“A screenshot is not proof of payment. Verify the transaction in your official bank/payment app or account statement.”**

Do not claim to verify settlement, authenticate a bank transaction, or detect every edited screenshot. If OCR is not available in the runtime, return a clear unavailable/error result; do not fake OCR output.

Endpoint: `POST /api/analyze/payment-screenshot`

### Step 6 — Media checker gate
Create the page and API contract, but keep the feature unavailable/coming soon unless a real model is actually integrated and documented. Do not generate random or hard-coded fake/genuine verdicts. A model must have documented source, licence, supported inputs, dataset provenance, evaluation, metrics, and limitations before being enabled.

Endpoint: `POST /api/analyze/media` may return HTTP 501 with a structured unavailable response until implemented.

### Step 7 — Frontend integration
Create responsive pages for:
- Home.
- Message Checker.
- URL Checker.
- Payment Screenshot Checker.
- Media Checker (coming soon until implemented).
- Safety Guide/About.

Connect every active checker to its actual API endpoint. Include:
- client-side input checks;
- loading state;
- duplicate-submit prevention;
- useful errors;
- result rendering;
- reset/try-again actions;
- accessible labels and focus states.

Use one reusable result component. Clearly separate Low, Medium, High, and Unable to assess. Show indicators, explanations, recommended next steps, and limitations.

### Step 8 — Testing
Add backend tests for:
- message indicators and benign messages;
- empty and oversized message input;
- valid and malformed URLs;
- IP-host, punycode, `@`, and non-HTTP URL cases;
- valid, invalid, oversized, and corrupted image uploads;
- OCR success/failure handling;
- temporary file cleanup;
- health endpoint and consistent errors.

Run tests and fix failures. Run frontend lint/build checks. Do not state tests passed unless you actually ran them.

### Step 9 — Security and privacy review
Verify:
- no URL fetch or navigation occurs in backend analysis;
- no uploaded file execution;
- MIME/content and size validation;
- temporary files cleaned up;
- no raw submitted content in logs;
- no secrets in source control;
- CORS restricted to configured frontend origins;
- safe error messages;
- no unnecessary persistence.

### Step 10 — Documentation
Create/update:
- `README.md`
- `.gitignore`
- frontend `.env.example`
- backend `.env.example`
- `SRS.md`
- `IMPLEMENTATION.md`

README must include project overview, features actually implemented, architecture, prerequisites, local setup, environment variables, API endpoints, tests, deployment steps, privacy notes, and limitations.

### Step 11 — Final verification
Start the frontend and backend if the environment allows. Verify all routes and API integration. Inspect desktop and mobile layouts. Fix console errors, broken navigation, overflow, and unreadable text.

At the end, provide a concise report containing:
1. Files created/updated.
2. Features actually implemented.
3. API endpoints.
4. Commands to run frontend and backend.
5. Tests actually executed and their real outcomes.
6. Environment variables still required.
7. Deployment steps or blockers.
8. Features intentionally left unavailable.
9. Known limitations.

Do not claim completion for anything that was not implemented and tested.

## 6. Design direction

Create a professional, trustworthy, human-designed interface:
- Light theme with white/off-white backgrounds.
- Navy/blue as the primary colour and restrained teal accents.
- Charcoal text and clear contrast.
- Large, readable typography and generous spacing.
- Strong information hierarchy.
- Consistent cards, buttons, form fields, and result panels.
- Responsive desktop, tablet, and mobile layouts.
- Subtle transitions only where they improve usability.
- Accessible labels, keyboard navigation, and visible focus states.

Avoid:
- dark-only backgrounds;
- neon colours and glowing effects;
- excessive gradients;
- glassmorphism;
- 3D AI illustrations;
- crowded dashboards;
- tiny text;
- decorative charts or fake statistics;
- fake activity counters, fake users, fake detection history, or fake accuracy claims.

The product should look like a credible cybersecurity utility, not a generic AI landing-page template.

## 7. Final instruction

Follow `SRS.md` and `IMPLEMENTATION.md` carefully. Build in phases, verify each phase, and prioritise correctness, explainability, privacy, and a working MVP over adding many superficial features. Do not skip testing or fabricate results.
