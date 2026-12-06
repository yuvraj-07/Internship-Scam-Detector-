"""Standalone request validation for internship offer assessments."""

from dataclasses import dataclass
import re
from typing import Any
from urllib.parse import urlparse

TERNARY_CHOICE_VALUES = ("yes", "no", "not_sure")
PAYMENT_DEMAND_VALUES = ("yes", "no")
PAYMENT_PURPOSE_VALUES = (
    "registration",
    "training",
    "equipment",
    "certificate",
    "independent_course",
    "other",
)

VALID_TERNARY_CHOICES = frozenset(TERNARY_CHOICE_VALUES)
VALID_PAYMENT_DEMAND_CHOICES = frozenset(PAYMENT_DEMAND_VALUES)
VALID_PAYMENT_PURPOSES = frozenset(PAYMENT_PURPOSE_VALUES)

REQUIRED_STRING_SPECS: dict[str, tuple[int, int, str]] = {
    "company_name": (2, 150, "Company name"),
    "internship_role": (2, 120, "Internship role"),
    "offer_text": (30, 10_000, "Offer text"),
}

REQUIRED_ENUM_SPECS: dict[str, tuple[str, tuple[str, ...]]] = {
    "payment_requested": ("Payment requested", PAYMENT_DEMAND_VALUES),
    "credentials_requested": ("Credentials requested", TERNARY_CHOICE_VALUES),
    "personal_documents_requested": (
        "Personal documents requested",
        TERNARY_CHOICE_VALUES,
    ),
}

OPTIONAL_STRING_SPECS: dict[str, tuple[int, str]] = {
    "recruiter_name": (100, "Recruiter name"),
    "duration": (50, "Duration"),
    "stipend": (100, "Stipend"),
}

CONDITIONAL_PAYMENT_FIELDS = (
    "payment_amount",
    "payment_purpose",
    "payment_purpose_details",
)

ALLOWED_FIELDS = frozenset(
    set(REQUIRED_STRING_SPECS)
    | set(REQUIRED_ENUM_SPECS)
    | set(OPTIONAL_STRING_SPECS)
    | {"company_website", "recruiter_email"}
    | set(CONDITIONAL_PAYMENT_FIELDS)
)

MAX_WEBSITE_LENGTH = 255
MAX_EMAIL_LENGTH = 150
MAX_PAYMENT_PURPOSE_DETAILS_LENGTH = 200
MAX_HOSTNAME_LENGTH = 253
MAX_EMAIL_LOCAL_LENGTH = 64

_HOSTNAME_LABEL_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$")


@dataclass(frozen=True)
class ValidationResult:
    """Structured result returned by assessment payload validation."""

    is_valid: bool
    cleaned_data: dict[str, Any] | None
    field_errors: dict[str, str]


def _is_valid_hostname(hostname: str) -> bool:
    """Validate basic dot-separated ASCII hostname syntax without network calls."""
    if not hostname or len(hostname) > MAX_HOSTNAME_LENGTH:
        return False
    if hostname.startswith(".") or hostname.endswith(".") or ".." in hostname:
        return False

    labels = hostname.split(".")
    if len(labels) < 2:
        return False

    for label in labels:
        if not _HOSTNAME_LABEL_RE.match(label):
            return False

    # Require at least two chars and one alphabetic char in the final label
    # so raw numeric IP strings (e.g. 127.0.0.1) are not accepted as domains.
    final_label = labels[-1]
    return len(final_label) >= 2 and any(ch.isalpha() for ch in final_label)


def _is_valid_website_syntax(raw_url: str) -> bool:
    """Validate optional company website URL or hostname syntax locally."""
    if any(ch.isspace() for ch in raw_url) or "@" in raw_url:
        return False

    if "://" in raw_url:
        scheme, _, rest = raw_url.partition("://")
        if scheme.lower() not in ("http", "https"):
            return False
        if not rest or rest.startswith("/"):
            return False
        parse_target = raw_url
    else:
        host_segment = raw_url.split("/")[0]
        if ":" in host_segment and "." not in host_segment.split(":")[0]:
            return False
        parse_target = f"https://{raw_url}"

    parsed = urlparse(parse_target)
    if parsed.netloc.endswith(":"):
        return False

    try:
        port = parsed.port
    except ValueError:
        return False

    if port is not None and not (1 <= port <= 65535):
        return False

    return _is_valid_hostname(parsed.hostname or "")


def _is_valid_email_syntax(email: str) -> bool:
    """Validate email syntax locally without DNS or MX lookups."""
    if any(ch.isspace() for ch in email) or email.count("@") != 1:
        return False

    local_part, domain_part = email.split("@")
    if not (1 <= len(local_part) <= MAX_EMAIL_LOCAL_LENGTH):
        return False
    if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
        return False
    if not _EMAIL_LOCAL_RE.match(local_part):
        return False

    return _is_valid_hostname(domain_part)


def _validate_required_string(
    payload: dict[str, Any],
    field: str,
    min_len: int,
    max_len: int,
    label: str,
    errors: dict[str, str],
) -> str | None:
    """Validate presence, string type, non-whitespace, and length bounds."""
    if field not in payload or payload[field] is None:
        errors[field] = f"{label} is required."
        return None

    value = payload[field]
    if not isinstance(value, str):
        errors[field] = f"{label} must be a string."
        return None

    cleaned = value.strip()
    if not cleaned:
        errors[field] = f"{label} cannot be empty or whitespace-only."
        return None

    if len(cleaned) < min_len:
        errors[field] = f"{label} must be at least {min_len} characters long."
        return None

    if len(cleaned) > max_len:
        errors[field] = f"{label} cannot exceed {max_len} characters."
        return None

    return cleaned


def _validate_enum_field(
    payload: dict[str, Any],
    field: str,
    label: str,
    allowed_values: tuple[str, ...],
    errors: dict[str, str],
) -> str | None:
    """Validate mandatory string enum choice against explicit allowed values."""
    choices_list = ", ".join(allowed_values)
    if field not in payload or payload[field] is None:
        errors[field] = f"{label} is required (must be one of: {choices_list})."
        return None

    value = payload[field]
    if not isinstance(value, str):
        errors[field] = f"{label} must be a string ({choices_list})."
        return None

    if value not in allowed_values:
        errors[field] = f"{label} must be one of: {choices_list}."
        return None

    return value


def _validate_optional_string(
    payload: dict[str, Any],
    field: str,
    max_len: int,
    label: str,
    errors: dict[str, str],
) -> str | None:
    """Validate optional non-empty string if present and non-null."""
    if field not in payload or payload[field] is None:
        return None

    value = payload[field]
    if not isinstance(value, str):
        errors[field] = f"{label} must be a string."
        return None

    cleaned = value.strip()
    if not cleaned:
        errors[field] = f"{label} cannot be empty or whitespace-only when provided."
        return None

    if len(cleaned) > max_len:
        errors[field] = f"{label} cannot exceed {max_len} characters."
        return None

    return cleaned


def _validate_conditional_payment_fields(
    payload: dict[str, Any],
    payment_requested: str | None,
    cleaned: dict[str, Any],
    errors: dict[str, str],
) -> None:
    """Enforce mandatory vs disallowed conditional payment fields."""
    if payment_requested == "yes":
        cleaned["payment_amount"] = _validate_required_string(
            payload, "payment_amount", 1, 50, "Payment amount", errors
        )
        cleaned["payment_purpose"] = _validate_enum_field(
            payload,
            "payment_purpose",
            "Payment purpose",
            PAYMENT_PURPOSE_VALUES,
            errors,
        )
        cleaned["payment_purpose_details"] = _validate_optional_string(
            payload,
            "payment_purpose_details",
            MAX_PAYMENT_PURPOSE_DETAILS_LENGTH,
            "Payment purpose details",
            errors,
        )
    elif payment_requested == "no":
        for field in CONDITIONAL_PAYMENT_FIELDS:
            if field in payload and payload[field] is not None:
                errors[field] = (
                    f"{field} must not be provided when payment_requested is 'no'."
                )
            else:
                cleaned[field] = None


def validate_assessment_input(payload: Any) -> ValidationResult:
    """Validate an incoming assessment request dictionary cleanly without Flask dependencies."""
    if not isinstance(payload, dict):
        return ValidationResult(
            is_valid=False,
            cleaned_data=None,
            field_errors={"payload": "Request body must be a JSON object."},
        )

    errors: dict[str, str] = {}
    cleaned: dict[str, Any] = {}

    # Reject unknown fields before evaluating individual field constraints
    unknown_keys = sorted(set(payload.keys()) - ALLOWED_FIELDS)
    for key in unknown_keys:
        errors[key] = f"Unexpected field '{key}' is not allowed."

    for field, (min_len, max_len, label) in REQUIRED_STRING_SPECS.items():
        cleaned[field] = _validate_required_string(
            payload, field, min_len, max_len, label, errors
        )

    for field, (label, allowed_values) in REQUIRED_ENUM_SPECS.items():
        cleaned[field] = _validate_enum_field(
            payload, field, label, allowed_values, errors
        )

    for field, (max_len, label) in OPTIONAL_STRING_SPECS.items():
        cleaned[field] = _validate_optional_string(
            payload, field, max_len, label, errors
        )

    website = _validate_optional_string(
        payload, "company_website", MAX_WEBSITE_LENGTH, "Company website", errors
    )
    if website is not None and not _is_valid_website_syntax(website):
        errors["company_website"] = (
            "Company website must be a valid URL or domain syntax (e.g., https://example.com)."
        )
    cleaned["company_website"] = website

    email = _validate_optional_string(
        payload, "recruiter_email", MAX_EMAIL_LENGTH, "Recruiter email", errors
    )
    if email is not None and not _is_valid_email_syntax(email):
        errors["recruiter_email"] = "Recruiter email must have a valid email address format."
    cleaned["recruiter_email"] = email

    _validate_conditional_payment_fields(
        payload, cleaned.get("payment_requested"), cleaned, errors
    )

    if errors:
        return ValidationResult(
            is_valid=False,
            cleaned_data=None,
            field_errors=errors,
        )

    return ValidationResult(
        is_valid=True,
        cleaned_data=cleaned,
        field_errors={},
    )
