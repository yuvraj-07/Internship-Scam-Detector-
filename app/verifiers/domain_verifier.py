"""Offline hostname extraction and syntax verification for submitted company websites."""

from dataclasses import dataclass
import ipaddress
import re
from typing import Any
from urllib.parse import urlparse

# Approved domain syntax statuses
DOMAIN_SYNTAX_VALID = "VALID"
DOMAIN_SYNTAX_INVALID = "INVALID"
DOMAIN_SYNTAX_NOT_PROVIDED = "NOT_PROVIDED"

VALID_DOMAIN_SYNTAX_STATUSES = frozenset({
    DOMAIN_SYNTAX_VALID,
    DOMAIN_SYNTAX_INVALID,
    DOMAIN_SYNTAX_NOT_PROVIDED,
})

# Website authenticity is permanently NOT_VERIFIED in offline verification
WEBSITE_AUTHENTICITY_NOT_VERIFIED = "NOT_VERIFIED"

# Boundaries aligned with Stage 2 request validation
MAX_WEBSITE_LENGTH = 255
MAX_HOSTNAME_LENGTH = 253

_HOSTNAME_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")


@dataclass(frozen=True)
class DomainVerificationResult:
    """Structured result returned by the offline website domain verifier."""

    domain_syntax: str
    hostname: str | None
    website_authenticity: str = WEBSITE_AUTHENTICITY_NOT_VERIFIED
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert result into a serializable dictionary."""
        return {
            "domain_syntax": self.domain_syntax,
            "hostname": self.hostname,
            "website_authenticity": self.website_authenticity,
            "explanation": self.explanation,
        }


def _is_raw_ip_address(candidate: str) -> bool:
    """Return True if candidate represents a raw IPv4 or IPv6 literal."""
    stripped = candidate.strip("[]")
    try:
        ipaddress.ip_address(stripped)
        return True
    except ValueError:
        return False


def _is_valid_hostname(hostname: str) -> bool:
    """Validate dot-separated ASCII hostname syntax aligned with Stage 2 rules.

    Consistent with Stage 2 validation:
    - Rejects empty strings and hostnames exceeding 253 characters.
    - Rejects leading dots, trailing DNS root dots, and consecutive dots.
    - Requires at least two dot-separated labels.
    - Enforces 1-63 char alphanumeric/internal-hyphen label syntax.
    - Rejects raw IP literals and non-alphabetic final labels.
    """
    if not hostname or len(hostname) > MAX_HOSTNAME_LENGTH:
        return False
    if hostname.startswith(".") or hostname.endswith(".") or ".." in hostname:
        return False
    if _is_raw_ip_address(hostname):
        return False

    labels = hostname.split(".")
    if len(labels) < 2:
        return False

    for label in labels:
        if not _HOSTNAME_LABEL_RE.match(label):
            return False

    final_label = labels[-1]
    return len(final_label) >= 2 and any(ch.isalpha() for ch in final_label)


def extract_and_validate_hostname(raw_website: str) -> str | None:
    """Extract, normalize, and validate hostname from a non-empty website string.

    Returns the normalized lowercase hostname if valid, or None if invalid.
    Performs zero network, DNS, TLS, or HTTP operations.
    """
    cleaned = raw_website.strip()
    if not cleaned or len(cleaned) > MAX_WEBSITE_LENGTH:
        return None
    if any(ch.isspace() for ch in cleaned) or "@" in cleaned:
        return None

    if "://" in cleaned:
        scheme, _, rest = cleaned.partition("://")
        if scheme.lower() not in ("http", "https"):
            return None
        if not rest or rest.startswith("/"):
            return None
        parse_target = cleaned
    else:
        host_segment = cleaned.split("/")[0]
        if ":" in host_segment and "." not in host_segment.split(":")[0]:
            return None
        parse_target = f"https://{cleaned}"

    try:
        parsed = urlparse(parse_target)
    except ValueError:
        return None

    if not parsed.netloc or parsed.netloc.endswith(":"):
        return None
    if parsed.username is not None or parsed.password is not None:
        return None

    try:
        port = parsed.port
    except ValueError:
        return None

    if port is not None and not (1 <= port <= 65535):
        return None

    raw_host = parsed.hostname
    if not raw_host:
        return None

    normalized_host = raw_host.lower()
    if not _is_valid_hostname(normalized_host):
        return None

    return normalized_host


class DomainVerifier:
    """Offline hostname extraction and syntax verifier for submitted company websites."""

    def verify(self, company_website: Any = None) -> DomainVerificationResult:
        """Extract and validate hostname syntax without any network activity."""
        if company_website is None:
            return DomainVerificationResult(
                domain_syntax=DOMAIN_SYNTAX_NOT_PROVIDED,
                hostname=None,
                website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
                explanation="No company website was provided.",
            )

        if not isinstance(company_website, str):
            return DomainVerificationResult(
                domain_syntax=DOMAIN_SYNTAX_INVALID,
                hostname=None,
                website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
                explanation=(
                    "Company website must be a valid URL or hostname string. "
                    "Website ownership, availability, and authenticity have not been verified."
                ),
            )

        cleaned = company_website.strip()
        if not cleaned:
            return DomainVerificationResult(
                domain_syntax=DOMAIN_SYNTAX_NOT_PROVIDED,
                hostname=None,
                website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
                explanation="No company website was provided.",
            )

        hostname = extract_and_validate_hostname(cleaned)
        if hostname is None:
            return DomainVerificationResult(
                domain_syntax=DOMAIN_SYNTAX_INVALID,
                hostname=None,
                website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
                explanation=(
                    "A valid hostname could not be extracted from the submitted company website. "
                    "Website ownership, availability, and authenticity have not been verified."
                ),
            )

        return DomainVerificationResult(
            domain_syntax=DOMAIN_SYNTAX_VALID,
            hostname=hostname,
            website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
            explanation=(
                "A syntactically valid hostname was extracted. Website ownership, "
                "availability, and authenticity have not been verified."
            ),
        )


def verify_domain(company_website: Any = None) -> DomainVerificationResult:
    """Functional convenience entry point for offline website domain verification."""
    return DomainVerifier().verify(company_website)
