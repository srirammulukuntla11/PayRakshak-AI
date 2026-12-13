"""Safe structural URL analyzer (never fetches, resolves, or executes URLs).

All checks run strictly offline on the parsed URL string using Python's
standard library (`urllib.parse`, `ipaddress`). No DNS resolution, HTTP request,
or browser navigation is ever performed.
"""

from __future__ import annotations

import ipaddress
import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

from app.schemas.analysis import AnalysisResponse, Indicator, RiskLevel


URL_RISK_THRESHOLDS = {
    "medium_min_score": 18,
    "high_min_score": 55,
    "high_min_indicators": 2,
}

URL_SHORTENER_DOMAINS = frozenset(
    {
        "bit.ly",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "ow.ly",
        "is.gd",
        "buff.ly",
        "rb.gy",
        "cutt.ly",
        "shorturl.at",
        "tiny.cc",
        "rebrand.ly",
        "v.gd",
        "surl.li",
    }
)

SUSPICIOUS_TLDS = frozenset(
    {
        "tk",
        "ml",
        "ga",
        "cf",
        "gq",
        "xyz",
        "top",
        "click",
        "work",
        "support",
        "buzz",
        "zip",
        "mov",
        "icu",
        "rest",
    }
)

COMMON_TWO_PART_SUFFIXES = frozenset(
    {
        "co.in",
        "org.in",
        "gov.in",
        "nic.in",
        "ac.in",
        "net.in",
        "edu.in",
        "co.uk",
        "org.uk",
        "ac.uk",
        "gov.uk",
        "com.au",
        "org.au",
        "co.jp",
    }
)

AUTH_OR_BANKING_LURE_TERMS = frozenset(
    {
        "login",
        "signin",
        "sign-in",
        "verify",
        "verification",
        "kyc",
        "update",
        "secure",
        "security",
        "account",
        "upi",
        "refund",
        "wallet",
        "banking",
        "reward",
        "claim",
        "support",
    }
)


class UrlValidationError(ValueError):
    """Raised when a submitted URL fails syntactic or scheme validation."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def _is_ip_host(hostname: str) -> bool:
    """Return True if hostname is a literal IPv4 or IPv6 address."""
    cleaned = hostname.strip("[]")
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        return False


def _determine_url_risk_level(score: int, indicators: List[Indicator]) -> RiskLevel:
    if not indicators or score < URL_RISK_THRESHOLDS["medium_min_score"]:
        return "low"

    has_high = any(ind.severity == "high" for ind in indicators)
    if (
        score >= URL_RISK_THRESHOLDS["high_min_score"]
        and (
            len(indicators) >= URL_RISK_THRESHOLDS["high_min_indicators"]
            or has_high
        )
    ):
        return "high"
    return "medium"


def parse_and_validate_url(raw_url: str, max_length: int) -> Tuple[str, str, Optional[int], str, str, Optional[str]]:
    """Validate and safely parse a URL without making any network requests.

    Returns:
        (cleaned_url, scheme, port, hostname, path, query)
    """
    cleaned = raw_url.strip()
    if not cleaned:
        raise UrlValidationError("INVALID_INPUT", "Please enter a URL to analyze.")

    if len(cleaned) > max_length:
        raise UrlValidationError(
            "INPUT_TOO_LONG",
            f"URL exceeds the maximum allowed length of {max_length} characters.",
        )

    if any(ch.isspace() or ord(ch) < 32 for ch in cleaned):
        raise UrlValidationError(
            "INVALID_URL",
            "URL contains whitespace or invalid control characters.",
        )

    try:
        parsed = urlsplit(cleaned)
    except ValueError:
        raise UrlValidationError("INVALID_URL", "The submitted URL could not be parsed.")

    scheme = (parsed.scheme or "").lower()
    if not scheme:
        raise UrlValidationError(
            "MISSING_SCHEME",
            "Please include http:// or https:// at the beginning of the URL.",
        )

    if scheme not in {"http", "https"}:
        raise UrlValidationError(
            "UNSUPPORTED_SCHEME",
            f"Only http:// and https:// URLs are supported for structural analysis (received '{scheme}:').",
        )

    hostname = parsed.hostname
    if not hostname:
        raise UrlValidationError(
            "INVALID_URL",
            "The URL must include a valid domain name or host.",
        )

    # Validate port parsing explicitly (urlsplit raises ValueError on bad ports)
    try:
        port = parsed.port
    except ValueError:
        raise UrlValidationError(
            "INVALID_URL",
            "The URL contains an invalid port number.",
        )

    if ".." in hostname or hostname.startswith(".") or hostname.endswith("."):
        raise UrlValidationError(
            "INVALID_URL",
            "The hostname contains invalid dot placement.",
        )

    return cleaned, scheme, port, hostname.lower(), parsed.path or "/", parsed.query or ""


def analyze_url(raw_url: str, max_length: int = 2048) -> AnalysisResponse:
    """Inspect a URL's structure without ever visiting, resolving, or fetching it."""
    cleaned, scheme, port, hostname, path, query = parse_and_validate_url(raw_url, max_length)
    parsed = urlsplit(cleaned)

    indicators: List[Indicator] = []
    recommendations: List[str] = []
    total_weight = 0

    def add_indicator(
        code: str,
        label: str,
        description: str,
        severity: str,
        weight: int,
        rec: Optional[str] = None,
    ) -> None:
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
        if rec and rec not in recommendations:
            recommendations.append(rec)

    # 1. Insecure HTTP scheme
    if scheme == "http":
        add_indicator(
            "insecure_http_scheme",
            "Unencrypted HTTP scheme",
            "The URL uses http:// instead of https://. Traffic over plain HTTP is not encrypted.",
            "medium",
            18,
            "Avoid entering passwords, banking details, or personal information on unencrypted http:// sites.",
        )

    # 2. User-info '@' syntax in authority section
    if "@" in parsed.netloc:
        add_indicator(
            "user_info_present",
            "User-info '@' syntax in URL",
            (
                "The URL contains '@' before the actual host. Attackers use "
                "https://trusted-brand.com@malicious-host.example to disguise the true destination."
            ),
            "high",
            35,
            "Do not open links that place a brand or email-like prefix before an '@' symbol.",
        )

    # 3. Literal IP address host
    is_ip = _is_ip_host(hostname)
    if is_ip:
        add_indicator(
            "ip_address_host",
            "IP address used as host",
            "The URL points directly to a numeric IP address instead of an official domain name.",
            "high",
            35,
            "Legitimate banking, shopping, and government portals rarely ask users to log in via raw IP addresses.",
        )

    # 4. Punycode / IDN homograph indicator
    has_punycode = "xn--" in hostname
    has_non_ascii = any(ord(ch) > 127 for ch in hostname)
    if has_punycode or has_non_ascii:
        add_indicator(
            "punycode_idn_host",
            "Internationalized or Punycode domain (IDN)",
            (
                "The domain uses Punycode ('xn--') or non-ASCII characters, which can sometimes "
                "be used in lookalike (homograph) domain attacks."
            ),
            "medium",
            25,
            "Inspect the domain spelling carefully or navigate to the service via an official bookmark.",
        )

    # 5. Non-standard port
    if port is not None and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        add_indicator(
            "unusual_port",
            f"Non-standard port ({port})",
            f"The URL explicitly targets port {port} instead of standard web ports (80/443).",
            "medium",
            20,
            "Be cautious of login or payment links that use unusual custom port numbers.",
        )

    # 6. URL shortener domain
    labels = hostname.split(".")
    base_two_labels = ".".join(labels[-2:]) if len(labels) >= 2 else hostname
    if hostname in URL_SHORTENER_DOMAINS or base_two_labels in URL_SHORTENER_DOMAINS:
        add_indicator(
            "url_shortener_domain",
            "URL shortener domain",
            "This link uses a URL-shortening service, which hides the true destination domain.",
            "medium",
            22,
            "Avoid trusting shortened links from unsolicited messages; verify the destination through an official source.",
        )

    # 7. Excessive subdomain depth or heavy hyphenation (only for domain hosts)
    if not is_ip:
        hyphen_count = hostname.count("-")
        effective_labels = labels[1:] if labels and labels[0] == "www" else labels
        if len(effective_labels) >= 2 and ".".join(effective_labels[-2:]) in COMMON_TWO_PART_SUFFIXES:
            registrable_depth = 2
        else:
            registrable_depth = 1
        subdomain_count = max(0, len(effective_labels) - registrable_depth - 1)
        if subdomain_count >= 2 or hyphen_count >= 3:
            add_indicator(
                "deceptive_subdomain_structure",
                "Complex subdomain or hyphenated host",
                (
                    f"The hostname has {len(labels)} dot-separated parts and {hyphen_count} hyphen(s). "
                    "Phishing links often stack brand names in subdomains or hyphenated prefixes."
                ),
                "medium",
                20,
                "Check the rightmost labels of the domain name to identify who actually owns the site.",
            )

        # 8. Suspicious TLD
        tld = labels[-1] if len(labels) >= 2 else ""
        if tld in SUSPICIOUS_TLDS:
            add_indicator(
                "suspicious_tld",
                f"Commonly abused top-level domain (.{tld})",
                f"The '.{tld}' top-level domain is frequently used in disposable or low-cost phishing campaigns.",
                "low",
                15,
            )

        # 9. Brand/auth lure keywords inside host/subdomain labels (excluding the path)
        host_tokens = set(re.split(r"[.\-_]+", hostname))
        matched_lures = sorted(host_tokens.intersection(AUTH_OR_BANKING_LURE_TERMS))
        if matched_lures and (len(labels) >= 3 or hyphen_count >= 1 or tld in SUSPICIOUS_TLDS):
            add_indicator(
                "lure_keywords_in_hostname",
                "Verification/banking keywords in hostname",
                (
                    f"The hostname includes action/security terms ({', '.join(matched_lures[:4])}) "
                    "alongside a multi-part, hyphenated, or uncommon domain structure."
                ),
                "medium",
                18,
            )

    # 10. Unusually long URL
    if len(cleaned) > 120:
        weight = 22 if len(cleaned) > 200 else 15
        add_indicator(
            "excessive_url_length",
            "Unusually long URL",
            f"The URL is {len(cleaned)} characters long, which can obscure the domain or embed tracking/redirect payloads.",
            "medium" if len(cleaned) > 200 else "low",
            weight,
        )

    # 11. Encoded obfuscation or suspicious redirect markers
    percent_encodings = len(re.findall(r"%[0-9a-fA-F]{2}", cleaned))
    has_nested_url = "http://" in query.lower() or "https://" in query.lower() or "//" in path.lstrip("/")
    if percent_encodings >= 6 or has_nested_url:
        add_indicator(
            "encoded_or_redirect_pattern",
            "URL encoding or nested redirect pattern",
            "The URL contains heavy percent-encoding or a nested URL/redirect pattern in the path or query string.",
            "medium",
            18,
        )

    risk_score = min(100, total_weight)
    risk_level = _determine_url_risk_level(risk_score, indicators)

    if risk_level == "high":
        summary = (
            f"Multiple or severe structural warning indicators ({len(indicators)}) were found in this URL. "
            "Do not open the link or enter credentials without independent verification."
        )
    elif risk_level == "medium":
        summary = (
            f"{len(indicators)} structural warning indicator(s) were found. "
            "Verify the domain independently before visiting or entering any sensitive details."
        )
    else:
        if indicators:
            summary = (
                "Only minor structural signals were detected. This does not mean the website is safe or legitimate."
            )
        else:
            summary = (
                "No configured structural warning indicators were detected in this URL. "
                "This does not mean the website is safe or legitimate."
            )

    default_recs = [
        "Verify the website by typing the official address manually or opening the official app instead of clicking links from messages.",
        "Confirm the exact registrable domain (just before the first '/') matches the organization you expect.",
        "Never enter OTPs, passwords, or payment details on a page reached through an unexpected link.",
    ]
    for rec in default_recs:
        if rec not in recommendations:
            recommendations.append(rec)

    limitations = [
        "PayRakshak AI did not visit, resolve, crawl, or download content from this URL.",
        "Absence of structural warning indicators does not establish that a URL is safe or legitimate.",
        "No live domain-age, SSL certificate, or external threat-reputation database was queried.",
    ]

    query_params = parse_qs(query, keep_blank_values=True)
    metadata: Dict[str, object] = {
        "scheme": scheme,
        "hostname": hostname,
        "port": port,
        "path_length": len(path),
        "query_param_count": len(query_params),
        "url_length": len(cleaned),
        "fetched_remotely": False,
        "rules_triggered_count": len(indicators),
    }

    return AnalysisResponse(
        status="completed",
        analysis_type="url",
        risk_level=risk_level,
        risk_score=risk_score,
        score_type="heuristic",
        summary=summary,
        indicators=indicators,
        recommendations=recommendations,
        limitations=limitations,
        metadata=metadata,
    )
