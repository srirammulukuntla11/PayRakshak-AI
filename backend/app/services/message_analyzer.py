"""Transparent rule-based scam message risk analyzer.

This module implements a documented, deterministic heuristic ruleset for
detecting common social-engineering and payment-fraud warning signs in plain
text. It is NOT a trained ML classifier and does not produce calibrated fraud
probabilities.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Pattern, Tuple

from app.schemas.analysis import AnalysisResponse, Indicator, IndicatorSeverity, RiskLevel


@dataclass(frozen=True)
class MessageRule:
    """Configurable rule category with explicit heuristic weight."""

    code: str
    label: str
    description: str
    severity: IndicatorSeverity
    weight: int
    patterns: Tuple[str, ...]
    recommendation: str


# Documented heuristic thresholds for message risk scoring (0-100 scale)
MESSAGE_RISK_THRESHOLDS = {
    "medium_min_score": 20,
    "high_min_score": 55,
    "high_min_indicators": 2,
}

# Configurable heuristic rules and weights
MESSAGE_RULES: Tuple[MessageRule, ...] = (
    MessageRule(
        code="credential_or_remote_access_request",
        label="Credential or remote-access request",
        description=(
            "The message asks for sensitive credentials (such as OTP, UPI PIN, ATM PIN, "
            "CVV, or password) or instructs installing a remote-access/screen-sharing app."
        ),
        severity="high",
        weight=35,
        patterns=(
            r"\b(?:share|send|enter|provide|tell|confirm|verify)\b.{0,35}\b(?:otp|o\.t\.p|upi\s*pin|atm\s*pin|mpin|tpin|pin|cvv|password|passcode)\b",
            r"\b(?:otp|upi\s*pin|atm\s*pin|mpin|cvv)\b.{0,30}\b(?:required|needed|mandatory|immediately|urgent|below|here)\b",
            r"\b(?:anydesk|teamviewer|quicksupport|rustdesk|ammyy|screen\s*shar(?:e|ing)|remote\s*access)\b",
        ),
        recommendation="Never share OTPs, UPI PINs, passwords, CVVs, or install remote-access apps for anyone claiming to be support.",
    ),
    MessageRule(
        code="payment_pressure_or_collect_trick",
        label="Payment demand or collect-request pressure",
        description=(
            "The message asks for a fee, deposit, or payment action, or claims you must "
            "approve a UPI request or enter your PIN to receive money."
        ),
        severity="high",
        weight=28,
        patterns=(
            r"\b(?:enter|type|put)\b.{0,30}\b(?:pin|upi\s*pin)\b.{0,30}\b(?:receive|accept|claim|credit|get\s*money|refund)\b",
            r"\b(?:scan|open)\b.{0,25}\b(?:qr|link)\b.{0,30}\b(?:receive|credit|refund|cashback)\b",
            r"\b(?:processing|registration|verification|clearance|customs|delivery|unlock)\s*(?:fee|charge|charges|deposit)\b",
            r"\b(?:pay|transfer|send)\b.{0,25}\b(?:rs\.?|inr|₹|\$)\s*\d+",
        ),
        recommendation="Remember: you never need to enter a UPI PIN, scan a QR code, or pay a fee to receive money.",
    ),
    MessageRule(
        code="account_threat_or_suspension",
        label="Account threat or suspension claim",
        description=(
            "The message warns of account blocking, KYC expiry, SIM deactivation, utility "
            "disconnection, or legal/police action."
        ),
        severity="high",
        weight=25,
        patterns=(
            r"\b(?:account|bank\s*account|upi|wallet|card|sim|number|kyc|electricity|power)\b.{0,35}\b(?:blocked|suspended|deactivated|frozen|closed|terminated|disconnected|expired|on\s*hold)\b",
            r"\b(?:kyc|pan|aadhaar)\b.{0,30}\b(?:update|expired|pending|incomplete|mandatory|verify)\b",
            r"\b(?:legal\s*action|arrest\s*warrant|cyber\s*cell|police\s*complaint|court\s*notice|customs\s*seized)\b",
        ),
        recommendation="Verify account, KYC, or utility status directly inside your official provider app—never via a link or number in an unsolicited message.",
    ),
    MessageRule(
        code="prize_or_reward_lure",
        label="Unexpected prize, lottery, or reward claim",
        description=(
            "The message promises unexpected lottery winnings, jackpots, free gifts, or "
            "unclaimed cashback."
        ),
        severity="high",
        weight=25,
        patterns=(
            r"\b(?:won|winner|congratulations|selected)\b.{0,35}\b(?:lottery|jackpot|prize|lucky\s*draw|reward|gift|cashback|car|iphone|crore|lakh)\b",
            r"\b(?:claim|collect|unlock)\b.{0,25}\b(?:prize|reward|lottery|winning|bonus|refund)\b",
        ),
        recommendation="Treat unexpected prizes, lotteries, or unsolicited cashback claims with extreme skepticism.",
    ),
    MessageRule(
        code="urgency_pressure",
        label="Urgency or countdown pressure",
        description=(
            "The message pressures you to act immediately or within a tight deadline, "
            "which reduces time for careful verification."
        ),
        severity="medium",
        weight=20,
        patterns=(
            r"\b(?:urgent|immediately|right\s*now|act\s*now|hurry|last\s*(?:chance|warning|reminder)|final\s*notice)\b",
            r"\b(?:within|in\s*next)\s*\d+\s*(?:min|mins|minutes|hr|hrs|hours|day|days)\b",
            r"\b(?:expires?\s*(?:today|tonight|soon|shortly)|today\s*only)\b",
        ),
        recommendation="Pause and resist artificial urgency. Legitimate institutions allow time for independent verification.",
    ),
    MessageRule(
        code="impersonation_cue",
        label="Institutional or support impersonation cue",
        description=(
            "The message references a bank, payment network, courier, or government authority "
            "in a pattern frequently used by impersonators."
        ),
        severity="medium",
        weight=18,
        patterns=(
            r"\b(?:dear\s*(?:customer|user|valued\s*member|account\s*holder))\b",
            r"\b(?:rbi|reserve\s*bank|npci|income\s*tax|customs|cyber\s*crime|sbi|hdfc|icici|axis|paytm|phonepe|gpay|google\s*pay|customer\s*care|helpline)\b.{0,40}\b(?:team|desk|officer|support|department|executive|alert|notice)\b",
            r"\b(?:official\s*(?:helpline|support|notice|agent))\b",
        ),
        recommendation="Contact the named bank, courier, or agency only through its verified official website or app.",
    ),
    MessageRule(
        code="suspicious_link_or_redirect",
        label="Shortened link or unverified contact redirection",
        description=(
            "The message includes a shortened link, raw IP URL, or asks you to call or "
            "message an unverified phone number, WhatsApp, or Telegram contact."
        ),
        severity="medium",
        weight=18,
        patterns=(
            r"https?://(?:bit\.ly|tinyurl\.com|t\.co|goo\.gl|ow\.ly|is\.gd|rb\.gy|cutt\.ly|shorturl\.at|tiny\.cc)/\S+",
            r"https?://\d{1,3}(?:\.\d{1,3}){3}\S*",
            r"\b(?:call|contact|whatsapp|telegram|msg)\b.{0,25}(?:\+?\d[\d\-\s]{8,14}\d|t\.me/|wa\.me/)",
        ),
        recommendation="Do not click shortened or unfamiliar links, and do not call phone numbers supplied inside suspicious messages.",
    ),
    MessageRule(
        code="secrecy_or_unrealistic_return",
        label="Secrecy request or unrealistic return promise",
        description=(
            "The message urges secrecy or promises guaranteed, unusually high financial returns."
        ),
        severity="low",
        weight=14,
        patterns=(
            r"\b(?:keep\s*(?:this\s*)?(?:secret|confidential)|do\s*not\s*(?:tell|share\s*with)\s*anyone)\b",
            r"\b(?:guaranteed\s*(?:profit|return|income)|double\s*your\s*money|risk[\s\-]*free\s*(?:profit|investment)|daily\s*income\s*(?:rs|₹|\$))\b",
        ),
        recommendation="Be cautious of requests for secrecy or promises of guaranteed, high investment returns.",
    ),
)

_COMPILED_RULES: Tuple[Tuple[MessageRule, Tuple[Pattern[str], ...]], ...] = tuple(
    (
        rule,
        tuple(re.compile(pat, flags=re.IGNORECASE) for pat in rule.patterns),
    )
    for rule in MESSAGE_RULES
)

_URL_PATTERN = re.compile(r"https?://[^\s<>\"']+", flags=re.IGNORECASE)


def normalize_message_text(text: str) -> str:
    """Normalize Unicode compatibility characters and collapse excess whitespace."""
    normalized = unicodedata.normalize("NFKC", text)
    normalized = re.sub(r"\s+", " ", normalized).strip()
    return normalized


def _determine_risk_level(score: int, indicators: List[Indicator]) -> RiskLevel:
    """Determine qualitative risk level using documented thresholds and multi-signal guards."""
    if not indicators or score < MESSAGE_RISK_THRESHOLDS["medium_min_score"]:
        return "low"

    has_high_severity = any(ind.severity == "high" for ind in indicators)
    if (
        score >= MESSAGE_RISK_THRESHOLDS["high_min_score"]
        and (
            len(indicators) >= MESSAGE_RISK_THRESHOLDS["high_min_indicators"]
            or has_high_severity
        )
    ):
        return "high"

    return "medium"


def analyze_message(text: str) -> AnalysisResponse:
    """Analyze a plain-text message and return a normalized explainable assessment."""
    normalized = normalize_message_text(text)

    matched_indicators: List[Indicator] = []
    matched_recommendations: List[str] = []
    total_weight = 0

    for rule, compiled_patterns in _COMPILED_RULES:
        if any(pattern.search(normalized) for pattern in compiled_patterns):
            matched_indicators.append(
                Indicator(
                    code=rule.code,
                    label=rule.label,
                    description=rule.description,
                    severity=rule.severity,
                )
            )
            total_weight += rule.weight
            if rule.recommendation not in matched_recommendations:
                matched_recommendations.append(rule.recommendation)

    # Check if an external http/https URL is present even if not a shortener
    contains_urls = _URL_PATTERN.findall(normalized)
    if contains_urls and not any(
        ind.code == "suspicious_link_or_redirect" for ind in matched_indicators
    ):
        matched_indicators.append(
            Indicator(
                code="embedded_url_present",
                label="Embedded web link detected",
                description=(
                    "The message contains one or more web links. Inspect the link in the "
                    "URL Checker before opening it."
                ),
                severity="info",
            )
        )

    risk_score = min(100, total_weight)
    risk_level = _determine_risk_level(risk_score, matched_indicators)

    # Build plain-language summary
    if risk_level == "high":
        summary = (
            f"Multiple or severe scam warning indicators ({len(matched_indicators)}) were detected "
            "in this message. Treat it as high risk until verified independently through an official channel."
        )
    elif risk_level == "medium":
        summary = (
            f"{len(matched_indicators)} warning indicator(s) were detected. Do not act on "
            "instructions or links in this message before verifying independently."
        )
    else:
        if matched_indicators:
            summary = (
                "Only minor or informational signals were detected. This does not prove the message "
                "is legitimate—always verify unexpected requests independently."
            )
        else:
            summary = (
                "No configured scam warning indicators were detected in this message. "
                "This does not guarantee the message is safe or genuine."
            )

    recommendations = list(matched_recommendations)
    default_recommendations = [
        "Verify any account, delivery, or payment claim directly inside the official app or website rather than replying to the message.",
        "Never share OTPs, UPI PINs, banking passwords, or remote-access permissions.",
        "If you suspect cyber fraud in India, you can report it via the official National Cyber Crime Reporting Portal (cybercrime.gov.in) or helpline 1930.",
    ]
    for rec in default_recommendations:
        if rec not in recommendations:
            recommendations.append(rec)

    limitations = [
        "This assessment uses a transparent rule-based heuristic score (0–100), not a trained AI probability or definitive fraud verdict.",
        "A single keyword or phrase is not treated as proof of fraud; context matters.",
        "Scammers constantly change phrasing—absence of detected indicators does not mean a message is safe.",
        "PayRakshak AI does not check sender phone numbers, email headers, or external reputation databases.",
    ]

    return AnalysisResponse(
        status="completed",
        analysis_type="message",
        risk_level=risk_level,
        risk_score=risk_score,
        score_type="heuristic",
        summary=summary,
        indicators=matched_indicators,
        recommendations=recommendations,
        limitations=limitations,
        metadata={
            "character_count": len(normalized),
            "word_count": len(normalized.split()),
            "urls_detected_count": len(contains_urls),
            "rules_triggered_count": len(matched_indicators),
        },
    )
