"""Indicator definitions, metadata, and structured warning construction."""

from dataclasses import dataclass
from typing import Any

# Approved finding statuses (5-status taxonomy)
FINDING_STATUS_USER_REPORTED = "USER_REPORTED"
FINDING_STATUS_DETECTED_IN_TEXT = "DETECTED_IN_TEXT"
FINDING_STATUS_INDEPENDENTLY_VERIFIED = "INDEPENDENTLY_VERIFIED"
FINDING_STATUS_UNABLE_TO_ASSESS = "UNABLE_TO_ASSESS"
FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT = "DERIVED_FROM_SUBMITTED_INPUT"

VALID_FINDING_STATUSES = frozenset({
    FINDING_STATUS_USER_REPORTED,
    FINDING_STATUS_DETECTED_IN_TEXT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    FINDING_STATUS_UNABLE_TO_ASSESS,
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
})

# Approved indicator codes
INDICATOR_FEE_UPFRONT_DEMAND = "FEE_UPFRONT_DEMAND"
INDICATOR_FEE_SUSPECTED_TEXT = "FEE_SUSPECTED_TEXT"
INDICATOR_SENSITIVE_CREDENTIALS = "SENSITIVE_CREDENTIALS"
INDICATOR_SENSITIVE_INFO_TEXT = "SENSITIVE_INFO_TEXT"
INDICATOR_DOMAIN_MISMATCH = "DOMAIN_MISMATCH"
INDICATOR_RECRUITER_PUBLIC_WEBMAIL = "RECRUITER_PUBLIC_WEBMAIL"
INDICATOR_NO_INTERVIEW_OFFER = "NO_INTERVIEW_OFFER"
INDICATOR_HIGH_PRESSURE_URGENCY = "HIGH_PRESSURE_URGENCY"
INDICATOR_UNREALISTIC_STIPEND = "UNREALISTIC_STIPEND"

# Severities
SEVERITY_CRITICAL = "Critical"
SEVERITY_MODERATE = "Moderate"
SEVERITY_WEAK = "Weak"

CHECK_AVAILABILITY_AVAILABLE = "AVAILABLE"


@dataclass(frozen=True)
class IndicatorDefinition:
    """Static catalog metadata for an approved risk indicator."""

    code: str
    name: str
    severity: str
    default_score: int
    default_finding_status: str
    default_explanation: str
    check_availability: str = CHECK_AVAILABILITY_AVAILABLE


INDICATOR_DEFINITIONS: dict[str, IndicatorDefinition] = {
    INDICATOR_FEE_UPFRONT_DEMAND: IndicatorDefinition(
        code=INDICATOR_FEE_UPFRONT_DEMAND,
        name="Mandatory Upfront Fee Demand",
        severity=SEVERITY_CRITICAL,
        default_score=65,
        default_finding_status=FINDING_STATUS_USER_REPORTED,
        default_explanation=(
            "A mandatory payment required to obtain an internship, secure selection, "
            "begin the role, or receive a promised certificate is a serious warning sign. "
            "While some training institutes charge tuition independently, genuine corporate "
            "internship appointments do not condition employment on upfront candidate fees."
        ),
    ),
    INDICATOR_FEE_SUSPECTED_TEXT: IndicatorDefinition(
        code=INDICATOR_FEE_SUSPECTED_TEXT,
        name="Fee Demand Mentioned in Text",
        severity=SEVERITY_MODERATE,
        default_score=35,
        default_finding_status=FINDING_STATUS_DETECTED_IN_TEXT,
        default_explanation=(
            "The offer text appears to request advance fees (such as registration fees, "
            "security deposits, or training charges) as a condition of the internship. "
            "Legitimate internships do not require candidates to pay fees to secure an "
            "appointment or certificate."
        ),
    ),
    INDICATOR_SENSITIVE_CREDENTIALS: IndicatorDefinition(
        code=INDICATOR_SENSITIVE_CREDENTIALS,
        name="Sensitive Credentials Requested",
        severity=SEVERITY_CRITICAL,
        default_score=65,
        default_finding_status=FINDING_STATUS_USER_REPORTED,
        default_explanation=(
            "The applicant reported requests for account security credentials (passwords, "
            "OTPs, or banking PINs). Legitimate employers never request account secrets, "
            "net banking passwords, or OTPs from candidates."
        ),
    ),
    INDICATOR_SENSITIVE_INFO_TEXT: IndicatorDefinition(
        code=INDICATOR_SENSITIVE_INFO_TEXT,
        name="Sensitive Credentials Mentioned in Text",
        severity=SEVERITY_MODERATE,
        default_score=35,
        default_finding_status=FINDING_STATUS_DETECTED_IN_TEXT,
        default_explanation=(
            "The offer text requests account passwords, OTPs, PINs, or banking credentials. "
            "Legitimate employers never request account secrets from candidates."
        ),
    ),
    INDICATOR_DOMAIN_MISMATCH: IndicatorDefinition(
        code=INDICATOR_DOMAIN_MISMATCH,
        name="Recruiter Email Domain Mismatch",
        severity=SEVERITY_MODERATE,
        default_score=20,
        default_finding_status=FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
        default_explanation=(
            "A potential mismatch was observed between the recruiter's email domain "
            "and the submitted company website. While sometimes explainable by external "
            "staffing agencies, domain discrepancies require verification."
        ),
    ),
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL: IndicatorDefinition(
        code=INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
        name="Public Webmail Domain Used by Recruiter",
        severity=SEVERITY_WEAK,
        default_score=15,
        default_finding_status=FINDING_STATUS_INDEPENDENTLY_VERIFIED,
        default_explanation=(
            "Domain classification against the local curated public-webmail provider list "
            "confirms the email uses a free public webmail provider, whereas corporate "
            "recruiters typically write from company domains. This verifies only the email "
            "provider classification; it does NOT verify the recruiter's identity, employment, "
            "authorization to represent the company, or the authenticity of the internship offer."
        ),
    ),
    INDICATOR_NO_INTERVIEW_OFFER: IndicatorDefinition(
        code=INDICATOR_NO_INTERVIEW_OFFER,
        name="Immediate Selection Without Interview",
        severity=SEVERITY_MODERATE,
        default_score=20,
        default_finding_status=FINDING_STATUS_DETECTED_IN_TEXT,
        default_explanation=(
            "The offer text indicates direct appointment or guaranteed selection without "
            "screening or assessment. Genuine employers evaluate candidates before issuing "
            "binding offers."
        ),
    ),
    INDICATOR_HIGH_PRESSURE_URGENCY: IndicatorDefinition(
        code=INDICATOR_HIGH_PRESSURE_URGENCY,
        name="Coercive Urgency Tactics",
        severity=SEVERITY_WEAK,
        default_score=15,
        default_finding_status=FINDING_STATUS_DETECTED_IN_TEXT,
        default_explanation=(
            "The offer text uses artificial urgency or coercive deadlines to rush acceptance, "
            "payment, or information disclosure before independent verification can take place."
        ),
    ),
    INDICATOR_UNREALISTIC_STIPEND: IndicatorDefinition(
        code=INDICATOR_UNREALISTIC_STIPEND,
        name="Exorbitant Guaranteed Compensation",
        severity=SEVERITY_WEAK,
        default_score=15,
        default_finding_status=FINDING_STATUS_DETECTED_IN_TEXT,
        default_explanation=(
            "The offer advertises unusually high guaranteed compensation for minimal work "
            "or no qualifications. Unrealistic earnings promises are a common tactic used to "
            "attract candidates into fraudulent schemes."
        ),
    ),
}


@dataclass(frozen=True)
class WarningIndicator:
    """Active scored warning indicator conforming strictly to the 8-field schema."""

    code: str
    name: str
    severity: str
    score_contribution: int
    finding_status: str
    supporting_evidence: str
    explanation: str
    check_availability: str = CHECK_AVAILABILITY_AVAILABLE

    def to_dict(self) -> dict[str, Any]:
        """Convert to the standard 8-field dictionary."""
        return {
            "code": self.code,
            "name": self.name,
            "severity": self.severity,
            "score_contribution": self.score_contribution,
            "finding_status": self.finding_status,
            "supporting_evidence": self.supporting_evidence,
            "explanation": self.explanation,
            "check_availability": self.check_availability,
        }


def create_warning_indicator(
    code: str,
    supporting_evidence: str,
    score_contribution: int | None = None,
    finding_status: str | None = None,
    explanation: str | None = None,
    name: str | None = None,
    severity: str | None = None,
    check_availability: str = CHECK_AVAILABILITY_AVAILABLE,
) -> WarningIndicator:
    """Construct a WarningIndicator using catalog defaults for unspecified attributes."""
    if code not in INDICATOR_DEFINITIONS:
        raise ValueError(f"Unknown indicator code: {code}")

    meta = INDICATOR_DEFINITIONS[code]
    return WarningIndicator(
        code=code,
        name=name or meta.name,
        severity=severity or meta.severity,
        score_contribution=(
            score_contribution
            if score_contribution is not None
            else meta.default_score
        ),
        finding_status=finding_status or meta.default_finding_status,
        supporting_evidence=supporting_evidence,
        explanation=explanation or meta.default_explanation,
        check_availability=check_availability or meta.check_availability,
    )
