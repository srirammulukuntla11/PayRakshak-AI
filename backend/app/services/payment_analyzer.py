"""Conservative payment screenshot analyzer based on OCR-extracted text.

This module inspects OCR text for visible payment details and potential warning
signs. It NEVER claims to verify bank settlement or prove authenticity.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from app.schemas.analysis import AnalysisResponse, Indicator, RiskLevel
from app.services.ocr_service import OcrExtractionResult

MANDATORY_PAYMENT_WARNING = (
    "A screenshot is not proof of payment. Verify the transaction in your official "
    "bank/payment app or account statement."
)

# Regex patterns for conservative extraction from Indian/global digital payment receipts
_CURRENCY_AMOUNT_RE = re.compile(
    r"(?:₹|\b(?:rs\.?|inr))\s*([0-9]{1,3}(?:,[0-9]{2,3})+(?:\.[0-9]{1,2})?|[0-9]+(?:\.[0-9]{1,2})?)(?!\d)",
    flags=re.IGNORECASE,
)
_UTR_LABELED_RE = re.compile(
    r"(?:utr|upi\s*ref(?:\s*no\.?)?|ref(?:erence)?\s*(?:no\.?|id)|txn\s*id|transaction\s*id)\s*[:#\-]?\s*([A-Z0-9]{8,24})",
    flags=re.IGNORECASE,
)
_TWELVE_DIGIT_UTR_RE = re.compile(r"\b(\d{12})\b")
_UPI_ID_RE = re.compile(r"\b([a-zA-Z0-9.\-_]{2,48}@[a-zA-Z]{2,24})\b")
_DATE_OR_TIME_RE = re.compile(
    r"(?:\b\d{1,2}[/\-]\d{1,2}[/\-]\d{2,4}\b|\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{2,4}\b|\b\d{1,2}:\d{2}(?::\d{2})?\s*(?:am|pm)?\b)",
    flags=re.IGNORECASE,
)

_POSITIVE_STATUS_RE = re.compile(
    r"\b(?:paid|payment\s*successful|successful|success|completed|credited|debited|sent)\b",
    flags=re.IGNORECASE,
)
_NEGATIVE_OR_PENDING_STATUS_RE = re.compile(
    r"\b(?:pending|processing|in\s*progress|failed|declined|expired|reversed|cancelled|canceled|on\s*hold)\b",
    flags=re.IGNORECASE,
)
_SUSPICIOUS_WORDING_RE = re.compile(
    r"\b(?:pay\s*fee|unlock|processing\s*fee|click\s*to\s*claim|will\s*be\s*credited\s*after|sample\s*receipt|test\s*transaction|fake|demo\s*payment|enter\s*pin\s*to\s*receive)\b",
    flags=re.IGNORECASE,
)


def _parse_amount(raw: str) -> Optional[float]:
    try:
        val = float(raw.replace(",", ""))
        if val > 0:
            return round(val, 2)
    except ValueError:
        return None
    return None


def build_ocr_unavailable_response(reason: str) -> AnalysisResponse:
    """Return an honest structured unavailable response when OCR cannot run."""
    return AnalysisResponse(
        status="unavailable",
        analysis_type="payment_screenshot",
        risk_level="unable_to_assess",
        risk_score=None,
        score_type=None,
        summary=(
            "Payment screenshot OCR is currently unavailable in this runtime environment. "
            f"{MANDATORY_PAYMENT_WARNING}"
        ),
        indicators=[
            Indicator(
                code="ocr_unavailable",
                label="OCR engine unavailable",
                description=reason,
                severity="info",
            )
        ],
        recommendations=[
            MANDATORY_PAYMENT_WARNING,
            "Open your official UPI/banking app and check your transaction history directly before releasing goods or money.",
        ],
        limitations=[
            reason,
            MANDATORY_PAYMENT_WARNING,
            "PayRakshak AI never fabricates or substitutes OCR results when the OCR engine is unavailable.",
        ],
        metadata={
            "mandatory_warning": MANDATORY_PAYMENT_WARNING,
            "ocr_available": False,
        },
    )


def analyze_payment_screenshot(
    ocr_result: OcrExtractionResult,
    expected_amount: Optional[float] = None,
    image_info: Optional[Dict[str, Any]] = None,
) -> AnalysisResponse:
    """Analyze OCR text extracted from a validated payment screenshot."""
    if not ocr_result.available:
        return build_ocr_unavailable_response(
            ocr_result.error or "No OCR engine is configured."
        )

    if ocr_result.error:
        return AnalysisResponse(
            status="error",
            analysis_type="payment_screenshot",
            risk_level="unable_to_assess",
            risk_score=None,
            score_type=None,
            summary=(
                "The image could not be processed by the OCR engine. "
                f"{MANDATORY_PAYMENT_WARNING}"
            ),
            indicators=[
                Indicator(
                    code="ocr_processing_failed",
                    label="OCR text extraction failed",
                    description=ocr_result.error,
                    severity="info",
                )
            ],
            recommendations=[
                MANDATORY_PAYMENT_WARNING,
                "Try uploading a sharper, uncropped screenshot, and always verify directly in your bank or UPI app.",
            ],
            limitations=[
                "OCR extraction failed on this image.",
                MANDATORY_PAYMENT_WARNING,
            ],
            metadata={
                "mandatory_warning": MANDATORY_PAYMENT_WARNING,
                "ocr_engine": ocr_result.engine,
            },
        )

    raw_text = (ocr_result.text or "").strip()
    alnum_count = sum(1 for ch in raw_text if ch.isalnum())
    if alnum_count < 8:
        return AnalysisResponse(
            status="completed",
            analysis_type="payment_screenshot",
            risk_level="unable_to_assess",
            risk_score=None,
            score_type=None,
            summary=(
                "Insufficient readable text could be extracted from the uploaded image to inspect payment fields. "
                f"{MANDATORY_PAYMENT_WARNING}"
            ),
            indicators=[
                Indicator(
                    code="insufficient_ocr_text",
                    label="Insufficient readable text",
                    description="OCR extracted too few characters to reliably identify transaction details.",
                    severity="info",
                )
            ],
            recommendations=[
                MANDATORY_PAYMENT_WARNING,
                "Check the transaction directly in your bank statement or UPI app.",
            ],
            limitations=[
                "Low-resolution, cropped, or stylized screenshots can limit OCR text extraction.",
                MANDATORY_PAYMENT_WARNING,
            ],
            metadata={
                "mandatory_warning": MANDATORY_PAYMENT_WARNING,
                "ocr_engine": ocr_result.engine,
                "extracted_text": raw_text,
                "extracted_fields": {},
                **(image_info or {}),
            },
        )

    # Extract conservative fields only when clearly matched
    raw_amounts = _CURRENCY_AMOUNT_RE.findall(raw_text)
    parsed_amounts: List[float] = []
    for amt_str in raw_amounts:
        parsed = _parse_amount(amt_str)
        if parsed is not None and parsed not in parsed_amounts:
            parsed_amounts.append(parsed)

    utr_matches = _UTR_LABELED_RE.findall(raw_text)
    twelve_digit_utrs = _TWELVE_DIGIT_UTR_RE.findall(raw_text)
    transaction_ref: Optional[str] = (
        utr_matches[0] if utr_matches else (twelve_digit_utrs[0] if twelve_digit_utrs else None)
    )

    upi_ids = _UPI_ID_RE.findall(raw_text)
    timestamps = _DATE_OR_TIME_RE.findall(raw_text)
    positive_status = _POSITIVE_STATUS_RE.findall(raw_text)
    negative_or_pending = _NEGATIVE_OR_PENDING_STATUS_RE.findall(raw_text)
    suspicious_wording = _SUSPICIOUS_WORDING_RE.findall(raw_text)

    extracted_fields: Dict[str, Any] = {}
    if parsed_amounts:
        extracted_fields["detected_amounts"] = parsed_amounts
    if transaction_ref:
        extracted_fields["transaction_reference"] = transaction_ref
    if upi_ids:
        extracted_fields["upi_ids"] = list(dict.fromkeys(upi_ids))[:3]
    if timestamps:
        extracted_fields["date_time_mentions"] = list(dict.fromkeys(timestamps))[:3]
    if negative_or_pending:
        extracted_fields["status_mentions"] = list(dict.fromkeys(negative_or_pending))
    elif positive_status:
        extracted_fields["status_mentions"] = list(dict.fromkeys(positive_status))

    indicators: List[Indicator] = []
    total_weight = 0

    def add_indicator(code: str, label: str, description: str, severity: str, weight: int) -> None:
        nonlocal total_weight
        indicators.append(
            Indicator(
                code=code,
                label=label,
                description=description,
                severity=severity,  # type: ignore[arg-type]
            )
        )
        total_weight += weight

    # Check 1: Pending, processing, or failed status wording
    if negative_or_pending:
        add_indicator(
            "non_completed_status",
            "Pending, failed, or non-final payment status",
            f"OCR text shows status wording ({', '.join(dict.fromkeys(negative_or_pending))}) that does not indicate a completed transfer.",
            "high",
            40,
        )

    # Check 2: Expected amount comparison (only when user provided expected_amount AND amount reliably extracted)
    if expected_amount is not None:
        if parsed_amounts:
            matches_expected = any(abs(amt - expected_amount) <= 0.01 for amt in parsed_amounts)
            if not matches_expected:
                add_indicator(
                    "expected_amount_mismatch",
                    "Detected amount differs from expected amount",
                    (
                        f"You entered an expected amount of {expected_amount:.2f}, whereas OCR extracted "
                        f"{', '.join(f'{a:.2f}' for a in parsed_amounts)}."
                    ),
                    "high",
                    40,
                )
        else:
            add_indicator(
                "amount_not_reliably_extracted",
                "Expected amount could not be confirmed in screenshot",
                "You entered an expected amount, but no clear currency-prefixed amount was reliably extracted by OCR.",
                "medium",
                20,
            )

    # Check 3: Multiple distinct currency amounts visible
    if len(parsed_amounts) > 1:
        add_indicator(
            "multiple_currency_amounts",
            "Multiple distinct currency amounts detected",
            (
                f"Multiple currency amounts ({', '.join(f'{a:.2f}' for a in parsed_amounts[:4])}) appear in the screenshot. "
                "Verify which amount corresponds to the actual transfer."
            ),
            "medium",
            22,
        )

    # Check 4: Missing transaction reference / UTR
    if not transaction_ref:
        add_indicator(
            "missing_transaction_reference",
            "No UTR or transaction reference detected",
            "OCR did not detect a clear 12-digit UTR or labeled transaction/reference ID in the visible text.",
            "medium",
            20,
        )

    # Check 5: Missing status or timestamp
    if not positive_status and not negative_or_pending:
        add_indicator(
            "missing_status_wording",
            "No clear payment status wording detected",
            "OCR could not identify standard payment status wording (such as Paid, Successful, Pending, or Failed).",
            "low",
            14,
        )
    if not timestamps:
        add_indicator(
            "missing_timestamp",
            "No date or time detected",
            "OCR did not detect a clear transaction date or time in the screenshot.",
            "low",
            12,
        )

    # Check 6: Unusual or suspicious wording
    if suspicious_wording:
        add_indicator(
            "suspicious_receipt_wording",
            "Unusual wording found in screenshot text",
            f"Detected unusual phrase(s): {', '.join(dict.fromkeys(suspicious_wording))}.",
            "high",
            30,
        )

    risk_score = min(100, total_weight)
    has_high = any(ind.severity == "high" for ind in indicators)
    if risk_score >= 55 or (has_high and len(indicators) >= 2) or (
        any(ind.code in {"expected_amount_mismatch", "non_completed_status"} for ind in indicators)
    ):
        risk_level: RiskLevel = "high"
    elif risk_score >= 20:
        risk_level = "medium"
    else:
        risk_level = "low"

    if risk_level == "high":
        summary = (
            "Warning signs or mismatches were detected in the extracted screenshot text. "
            f"{MANDATORY_PAYMENT_WARNING}"
        )
    elif risk_level == "medium":
        summary = (
            "Some expected transaction details were missing or ambiguous in the OCR text. "
            f"{MANDATORY_PAYMENT_WARNING}"
        )
    else:
        summary = (
            "Basic visible fields were extracted with few or no heuristic inconsistencies. "
            "However, screenshots can still be edited or fabricated—always verify in your official app."
        )

    recommendations = [
        MANDATORY_PAYMENT_WARNING,
        "Check the UTR / transaction reference directly in your banking or UPI app before handing over goods or services.",
        "Do not accept urgent pressure from a buyer or sender to skip checking your own account balance.",
    ]

    limitations = [
        MANDATORY_PAYMENT_WARNING,
        "OCR text extraction and heuristic checks cannot confirm bank settlement or detect all professionally edited screenshots.",
        "Visual layout tampering, font substitution, and cropped metadata are not fully detectable from OCR text alone.",
    ]

    return AnalysisResponse(
        status="completed",
        analysis_type="payment_screenshot",
        risk_level=risk_level,
        risk_score=risk_score,
        score_type="heuristic",
        summary=summary,
        indicators=indicators,
        recommendations=recommendations,
        limitations=limitations,
        metadata={
            "mandatory_warning": MANDATORY_PAYMENT_WARNING,
            "ocr_engine": ocr_result.engine,
            "extracted_text": raw_text,
            "extracted_fields": extracted_fields,
            **(image_info or {}),
        },
    )
