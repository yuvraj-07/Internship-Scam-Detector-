"""Unit tests for Stage 3 — Risk Assessment Engine."""

from typing import Any
import pytest

from app.engine import (
    CHECK_AVAILABILITY_AVAILABLE,
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
    FINDING_STATUS_DETECTED_IN_TEXT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    FINDING_STATUS_USER_REPORTED,
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_FEE_SUSPECTED_TEXT,
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_HIGH_PRESSURE_URGENCY,
    INDICATOR_NO_INTERVIEW_OFFER,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    INDICATOR_SENSITIVE_CREDENTIALS,
    INDICATOR_SENSITIVE_INFO_TEXT,
    INDICATOR_UNREALISTIC_STIPEND,
    RISK_CATEGORY_HIGH,
    RISK_CATEGORY_LOW,
    RISK_CATEGORY_POTENTIAL,
    RISK_LABEL_HIGH,
    RISK_LABEL_LOW,
    RISK_LABEL_POTENTIAL,
    SEVERITY_CRITICAL,
    SEVERITY_MODERATE,
    SEVERITY_WEAK,
    RiskAssessmentResult,
    RiskEngine,
    WarningIndicator,
    assess_offer,
    create_warning_indicator,
    get_risk_category,
)


@pytest.fixture
def clean_base_payload() -> dict[str, Any]:
    """Return a clean, valid assessment payload that triggers zero warnings."""
    return {
        "company_name": "Acme Technologies",
        "company_website": "https://acmetech.com",
        "recruiter_name": "Priya Sharma",
        "recruiter_email": "priya.sharma@acmetech.com",
        "internship_role": "Software Engineering Intern",
        "duration": "3 months",
        "stipend": "₹25,000 per month",
        "offer_text": (
            "We are pleased to extend an offer for the Software Engineering Internship "
            "at our Bengaluru headquarters. You will be working on modern web architectures. "
            "Please review the attached terms and confirm your acceptance."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
        "payment_amount": None,
        "payment_purpose": None,
        "payment_purpose_details": None,
    }


REQUIRED_INDICATOR_SCHEMA_FIELDS = {
    "code",
    "name",
    "severity",
    "score_contribution",
    "finding_status",
    "supporting_evidence",
    "explanation",
    "check_availability",
}


# ===========================================================================
# 1. Mandatory Upfront Payment (+65, USER_REPORTED)
# ===========================================================================

def test_mandatory_payment_requested_yes(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹2,500"
    clean_base_payload["payment_purpose"] = "registration"
    clean_base_payload["payment_purpose_details"] = "Mandatory registration fee"

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 65
    assert result.risk_category == RISK_CATEGORY_HIGH
    assert result.risk_label == RISK_LABEL_HIGH
    assert len(result.warning_indicators) == 1

    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_FEE_UPFRONT_DEMAND
    assert ind["name"] == "Mandatory Upfront Fee Demand"
    assert ind["severity"] == SEVERITY_CRITICAL
    assert ind["score_contribution"] == 65
    assert ind["finding_status"] == FINDING_STATUS_USER_REPORTED
    assert "₹2,500" in ind["supporting_evidence"]
    assert "registration" in ind["supporting_evidence"]
    assert ind["check_availability"] == CHECK_AVAILABILITY_AVAILABLE


@pytest.mark.parametrize(
    "purpose",
    [
        "registration",
        "training",
        "equipment",
        "certificate",
        "independent_course",
        "other",
    ],
)
def test_mandatory_payment_purposes_provide_context_without_changing_score(
    clean_base_payload, purpose
):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "1000"
    clean_base_payload["payment_purpose"] = purpose

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 65
    assert result.risk_category == RISK_CATEGORY_HIGH
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_FEE_UPFRONT_DEMAND
    assert ind["score_contribution"] == 65
    assert purpose in ind["supporting_evidence"]


def test_payment_requested_no_adds_no_fee_penalty(clean_base_payload):
    clean_base_payload["payment_requested"] = "no"
    result = assess_offer(clean_base_payload)

    fee_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] in (INDICATOR_FEE_UPFRONT_DEMAND, INDICATOR_FEE_SUSPECTED_TEXT)
    ]
    assert len(fee_inds) == 0


# ===========================================================================
# 2. Text-Detected Payment (+35, DETECTED_IN_TEXT)
# ===========================================================================

def test_fee_detected_in_text(clean_base_payload):
    clean_base_payload["payment_requested"] = "no"
    clean_base_payload["offer_text"] = (
        "Congratulations on your selection. Candidates must pay a registration fee of "
        "Rs. 1,500 to confirm their seat and start the internship training."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 35
    assert result.risk_category == RISK_CATEGORY_POTENTIAL
    assert result.risk_label == RISK_LABEL_POTENTIAL

    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_FEE_SUSPECTED_TEXT
    assert ind["name"] == "Fee Demand Mentioned in Text"
    assert ind["severity"] == SEVERITY_MODERATE
    assert ind["score_contribution"] == 35
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT
    assert "registration fee" in ind["supporting_evidence"].lower()


@pytest.mark.parametrize(
    "clean_text",
    [
        "This internship is free of cost. We never charge any registration fees or deposits.",
        "Beware of fraudulent recruiters asking for money. We do not demand any payment.",
        "An optional certification course is available for interested students from a third party.",
        "Our enterprise software helps corporate clients process automated transaction fees.",
    ],
)
def test_fee_exclusions_in_text(clean_base_payload, clean_text):
    clean_base_payload["payment_requested"] = "no"
    clean_base_payload["offer_text"] = clean_text + " Standard terms and conditions apply."

    result = assess_offer(clean_base_payload)

    fee_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] == INDICATOR_FEE_SUSPECTED_TEXT
    ]
    assert len(fee_inds) == 0


# ===========================================================================
# 3. Sensitive Credentials (+65, USER_REPORTED)
# ===========================================================================

def test_credentials_requested_yes(clean_base_payload):
    clean_base_payload["credentials_requested"] = "yes"

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 65
    assert result.risk_category == RISK_CATEGORY_HIGH
    assert len(result.warning_indicators) == 1

    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_SENSITIVE_CREDENTIALS
    assert ind["name"] == "Sensitive Credentials Requested"
    assert ind["severity"] == SEVERITY_CRITICAL
    assert ind["score_contribution"] == 65
    assert ind["finding_status"] == FINDING_STATUS_USER_REPORTED
    assert ind["check_availability"] == CHECK_AVAILABILITY_AVAILABLE


def test_personal_documents_yes_does_not_trigger_credentials_penalty(clean_base_payload):
    clean_base_payload["credentials_requested"] = "no"
    clean_base_payload["personal_documents_requested"] = "yes"

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    assert result.risk_category == RISK_CATEGORY_LOW
    cred_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] in (INDICATOR_SENSITIVE_CREDENTIALS, INDICATOR_SENSITIVE_INFO_TEXT)
    ]
    assert len(cred_inds) == 0


def test_credentials_not_sure_adds_zero_points_and_moves_to_unverified(clean_base_payload):
    clean_base_payload["credentials_requested"] = "not_sure"

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    cred_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] == INDICATOR_SENSITIVE_CREDENTIALS
    ]
    assert len(cred_inds) == 0

    unverified = [
        c for c in result.unverified_checks if c["check"] == "credentials_requested"
    ]
    assert len(unverified) == 1
    assert unverified[0]["status"] == "INCONCLUSIVE"


# ===========================================================================
# 4. Text-Detected Credentials (+35, DETECTED_IN_TEXT)
# ===========================================================================

def test_credentials_detected_in_text(clean_base_payload):
    clean_base_payload["credentials_requested"] = "no"
    clean_base_payload["offer_text"] = (
        "To activate your corporate payroll profile, please send your net banking password "
        "and bank OTP to our HR processing email."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 35
    assert result.risk_category == RISK_CATEGORY_POTENTIAL

    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_SENSITIVE_INFO_TEXT
    assert ind["name"] == "Sensitive Credentials Mentioned in Text"
    assert ind["severity"] == SEVERITY_MODERATE
    assert ind["score_contribution"] == 35
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT
    assert "net banking password" in ind["supporting_evidence"].lower()


@pytest.mark.parametrize(
    "clean_text",
    [
        "Security Alert: Never share your OTP, bank password, or UPI PIN with anyone.",
        "We will never ask for your password or confidential login credentials.",
        "Please submit your college ID card, resume, and degree transcripts.",
        "Please provide your PAN copy and Aadhaar card for statutory employee records.",
    ],
)
def test_credentials_exclusions_in_text(clean_base_payload, clean_text):
    clean_base_payload["credentials_requested"] = "no"
    clean_base_payload["offer_text"] = clean_text + " Standard corporate onboarding process."

    result = assess_offer(clean_base_payload)

    cred_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] == INDICATOR_SENSITIVE_INFO_TEXT
    ]
    assert len(cred_inds) == 0


# ===========================================================================
# 5. Deduplication Rules
# ===========================================================================

def test_deduplication_rule_1_fee_upfront_supersedes_text_fee(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹3,000"
    clean_base_payload["payment_purpose"] = "training"
    clean_base_payload["offer_text"] = (
        "Congratulations. You must pay training fee of Rs. 3000 to start the internship."
    )

    result = assess_offer(clean_base_payload)

    # Rule 1: retain +65 only (not 65 + 35 = 100)
    assert result.risk_score == 65
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["code"] == INDICATOR_FEE_UPFRONT_DEMAND

    # Verify text corroboration is retained
    assert "training fee" in result.warning_indicators[0]["supporting_evidence"].lower()
    assert any(
        s["code"] == INDICATOR_FEE_SUSPECTED_TEXT for s in result.suppressed_indicators
    )


def test_deduplication_rule_2_credentials_upfront_supersedes_text_credentials(clean_base_payload):
    clean_base_payload["credentials_requested"] = "yes"
    clean_base_payload["offer_text"] = (
        "Please send your net banking password and OTP to complete your verification."
    )

    result = assess_offer(clean_base_payload)

    # Rule 2: retain +65 only
    assert result.risk_score == 65
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["code"] == INDICATOR_SENSITIVE_CREDENTIALS

    assert "net banking password" in result.warning_indicators[0]["supporting_evidence"].lower()
    assert any(
        s["code"] == INDICATOR_SENSITIVE_INFO_TEXT for s in result.suppressed_indicators
    )


def test_distinct_payment_and_credential_events_both_count_and_cap_at_100(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹5,000"
    clean_base_payload["payment_purpose"] = "equipment"
    clean_base_payload["credentials_requested"] = "yes"

    result = assess_offer(clean_base_payload)

    # 65 + 65 = 130, capped at 100
    assert result.risk_score == 100
    assert result.risk_category == RISK_CATEGORY_HIGH
    codes = {ind["code"] for ind in result.warning_indicators}
    assert codes == {INDICATOR_FEE_UPFRONT_DEMAND, INDICATOR_SENSITIVE_CREDENTIALS}


# ===========================================================================
# 6. Verification Findings & Domain / Webmail Precedence
# ===========================================================================

def test_domain_mismatch_verification_finding_aggregation(clean_base_payload):
    verification_findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Recruiter domain othercorp.com does not match acmetech.com",
            "score_contribution": 20,
        }
    ]

    result = assess_offer(clean_base_payload, verification_findings=verification_findings)

    assert result.risk_score == 20
    assert result.risk_category == RISK_CATEGORY_LOW
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_DOMAIN_MISMATCH
    assert ind["score_contribution"] == 20
    assert ind["finding_status"] == FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT


def test_public_webmail_precedence_suppresses_domain_mismatch(clean_base_payload):
    verification_findings = [
        {
            "code": INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
            "finding_status": FINDING_STATUS_INDEPENDENTLY_VERIFIED,
            "supporting_evidence": "priya.hr@gmail.com",
            "score_contribution": 15,
        },
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Recruiter domain gmail.com does not match acmetech.com",
            "score_contribution": 20,
        },
    ]

    result = assess_offer(clean_base_payload, verification_findings=verification_findings)

    # Precedence: webmail (+15) suppresses domain mismatch (+20). Retain +15 only.
    assert result.risk_score == 15
    assert result.risk_category == RISK_CATEGORY_LOW
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL
    assert ind["finding_status"] == FINDING_STATUS_INDEPENDENTLY_VERIFIED

    # Check suppression record
    assert any(
        s["code"] == INDICATOR_DOMAIN_MISMATCH for s in result.suppressed_indicators
    )


def test_verification_findings_safely_reject_malformed_entries(clean_base_payload):
    engine = RiskEngine()
    assert engine.validate_verification_finding(None) is None
    assert engine.validate_verification_finding("invalid_type") is None
    assert engine.validate_verification_finding({"code": "UNKNOWN_CODE"}) is None
    assert engine.validate_verification_finding({
        "code": INDICATOR_DOMAIN_MISMATCH,
        "finding_status": "INVALID_STATUS",
    }) is None
    assert engine.validate_verification_finding({
        "code": INDICATOR_DOMAIN_MISMATCH,
        "score_contribution": -10,
    }) is None

    # Valid WarningIndicator object
    valid_ind = create_warning_indicator(INDICATOR_DOMAIN_MISMATCH, "evidence")
    assert engine.validate_verification_finding(valid_ind) == valid_ind


# ===========================================================================
# 7. Guaranteed Selection Without Interview (+20, DETECTED_IN_TEXT)
# ===========================================================================

def test_no_interview_offer_standalone(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "Congratulations! You are selected directly without any interview or screening test. "
        "Your appointment letter is attached."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 20
    assert result.risk_category == RISK_CATEGORY_LOW
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_NO_INTERVIEW_OFFER
    assert ind["severity"] == SEVERITY_MODERATE
    assert ind["score_contribution"] == 20
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT


def test_no_interview_offer_excluded_when_portfolio_reviewed(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "After reviewing your resume and GitHub portfolio, we are pleased to offer you "
        "the internship position directly."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_no_interview_suppressed_when_part_of_payment_event(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹2,000"
    clean_base_payload["payment_purpose"] = "registration"
    clean_base_payload["offer_text"] = (
        "Pay registration fee of Rs. 2000 to get guaranteed selection without interview."
    )

    result = assess_offer(clean_base_payload)

    # Retain +65 for payment; no_interview (+20) is suppressed as part of same payment event
    assert result.risk_score == 65
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["code"] == INDICATOR_FEE_UPFRONT_DEMAND
    assert any(
        s["code"] == INDICATOR_NO_INTERVIEW_OFFER for s in result.suppressed_indicators
    )


# ===========================================================================
# 8. High-Pressure Urgency Tactics (+15, DETECTED_IN_TEXT)
# ===========================================================================

def test_high_pressure_urgency_standalone(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "This offer expires in 2 hours. Respond within 2 hours or your seat will be cancelled "
        "and given to another candidate."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 15
    assert result.risk_category == RISK_CATEGORY_LOW
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_HIGH_PRESSURE_URGENCY
    assert ind["score_contribution"] == 15
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT


def test_ordinary_deadlines_do_not_trigger_urgency(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "Our application deadline is next Friday at 5 PM. Please submit your assignment "
        "before the deadline."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_urgency_suppressed_when_attached_only_to_payment(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹1,500"
    clean_base_payload["payment_purpose"] = "registration"
    clean_base_payload["offer_text"] = (
        "Immediate payment required or your seat is cancelled. Pay within 2 hours."
    )

    result = assess_offer(clean_base_payload)

    # Urgency attached to payment demand: suppressed from separate score (+15)
    assert result.risk_score == 65
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["code"] == INDICATOR_FEE_UPFRONT_DEMAND
    assert any(
        s["code"] == INDICATOR_HIGH_PRESSURE_URGENCY for s in result.suppressed_indicators
    )


# ===========================================================================
# 9. Conservative Unrealistic Stipend (+15, DETECTED_IN_TEXT)
# ===========================================================================

def test_unrealistic_stipend_detected_with_minimal_work(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "Guaranteed stipend of Rs. 60,000 per month with no skills or experience required. "
        "Simple typing work from home."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 15
    assert result.risk_category == RISK_CATEGORY_LOW
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_UNREALISTIC_STIPEND
    assert ind["score_contribution"] == 15
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT


def test_normal_high_stipend_does_not_trigger_unrealistic_stipend(clean_base_payload):
    clean_base_payload["offer_text"] = (
        "We are pleased to offer a competitive stipend of ₹80,000 per month for our "
        "Software Engineering Intern position in Bengaluru after our rigorous interview process."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


# ===========================================================================
# 10. Risk Category Boundaries & Score Cap
# ===========================================================================

@pytest.mark.parametrize(
    ("score", "expected_cat", "expected_label"),
    [
        (0, RISK_CATEGORY_LOW, RISK_LABEL_LOW),
        (15, RISK_CATEGORY_LOW, RISK_LABEL_LOW),
        (25, RISK_CATEGORY_LOW, RISK_LABEL_LOW),
        (26, RISK_CATEGORY_POTENTIAL, RISK_LABEL_POTENTIAL),
        (35, RISK_CATEGORY_POTENTIAL, RISK_LABEL_POTENTIAL),
        (60, RISK_CATEGORY_POTENTIAL, RISK_LABEL_POTENTIAL),
        (61, RISK_CATEGORY_HIGH, RISK_LABEL_HIGH),
        (65, RISK_CATEGORY_HIGH, RISK_LABEL_HIGH),
        (80, RISK_CATEGORY_HIGH, RISK_LABEL_HIGH),
        (100, RISK_CATEGORY_HIGH, RISK_LABEL_HIGH),
    ],
)
def test_get_risk_category_boundaries(score, expected_cat, expected_label):
    cat, label = get_risk_category(score)
    assert cat == expected_cat
    assert label == expected_label


def test_score_capped_at_100_and_does_not_exceed(clean_base_payload):
    # Multiple critical and moderate indicators
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹5,000"
    clean_base_payload["payment_purpose"] = "registration"
    clean_base_payload["credentials_requested"] = "yes"
    verification_findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "score_contribution": 20,
            "supporting_evidence": "Domain mismatch",
        }
    ]

    result = assess_offer(clean_base_payload, verification_findings=verification_findings)

    # 65 + 65 + 20 = 150 -> capped at 100
    assert result.risk_score == 100
    assert result.risk_category == RISK_CATEGORY_HIGH


# ===========================================================================
# 11. Zero-Score Behaviour & Score Disclaimer
# ===========================================================================

def test_zero_score_clean_offer(clean_base_payload):
    result = assess_offer(clean_base_payload)

    assert result.risk_score == 0
    assert result.risk_category == RISK_CATEGORY_LOW
    assert result.risk_label == RISK_LABEL_LOW
    assert len(result.warning_indicators) == 0
    assert "No critical red flags" in result.summary
    assert "does NOT guarantee legitimacy" in result.score_disclaimer


# ===========================================================================
# 12. Warning Indicator Schema Validation (Strict 8 Fields)
# ===========================================================================

def test_warning_indicator_schema_conformance(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹2,500"
    clean_base_payload["payment_purpose"] = "registration"

    verification_findings = [
        {
            "code": INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
            "finding_status": FINDING_STATUS_INDEPENDENTLY_VERIFIED,
            "supporting_evidence": "priya.hr@gmail.com",
            "score_contribution": 15,
        }
    ]

    result = assess_offer(clean_base_payload, verification_findings=verification_findings)

    assert len(result.warning_indicators) == 2
    for ind in result.warning_indicators:
        assert set(ind.keys()) == REQUIRED_INDICATOR_SCHEMA_FIELDS
        assert isinstance(ind["code"], str)
        assert isinstance(ind["name"], str)
        assert ind["severity"] in (SEVERITY_CRITICAL, SEVERITY_MODERATE, SEVERITY_WEAK)
        assert isinstance(ind["score_contribution"], int) and ind["score_contribution"] > 0
        assert ind["finding_status"] in (
            FINDING_STATUS_USER_REPORTED,
            FINDING_STATUS_DETECTED_IN_TEXT,
            FINDING_STATUS_INDEPENDENTLY_VERIFIED,
            FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
        )
        assert isinstance(ind["supporting_evidence"], str)
        assert isinstance(ind["explanation"], str)
        assert ind["check_availability"] == CHECK_AVAILABILITY_AVAILABLE


# ===========================================================================
# 13. Separation of Unverified Checks
# ===========================================================================

def test_unverified_checks_separated_from_scored_warnings(clean_base_payload):
    clean_base_payload["company_website"] = None
    clean_base_payload["recruiter_email"] = None
    clean_base_payload["credentials_requested"] = "not_sure"
    clean_base_payload["personal_documents_requested"] = "not_sure"

    result = assess_offer(clean_base_payload)

    # None of the unverified / omitted checks should add points or enter warning_indicators
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0

    unverified_names = {c["check"] for c in result.unverified_checks}
    assert "company_website" in unverified_names
    assert "recruiter_email" in unverified_names
    assert "credentials_requested" in unverified_names
    assert "personal_documents_requested" in unverified_names
    assert "website_authenticity" in unverified_names
    assert "recruiter_employment_status" in unverified_names

    for check in result.unverified_checks:
        assert check["status"] in ("NOT_PROVIDED", "INCONCLUSIVE", "UNAVAILABLE")
        assert "reason" in check and len(check["reason"]) > 0


# ===========================================================================
# 14. Serialization
# ===========================================================================

def test_risk_assessment_result_to_dict(clean_base_payload):
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹1,000"
    clean_base_payload["payment_purpose"] = "registration"

    result = assess_offer(clean_base_payload)
    d = result.to_dict()

    assert isinstance(d, dict)
    assert d["risk_score"] == 65
    assert d["risk_category"] == "high"
    assert "warning_indicators" in d
    assert "unverified_checks" in d
    assert "summary" in d
    assert "score_disclaimer" in d
    assert "suppressed_indicators" in d


# ===========================================================================
# 15. Stage 3.1 Precision Corrections: Blank Cheque Exclusion
# ===========================================================================

@pytest.mark.parametrize(
    "cheque_phrase",
    [
        "Please submit a blank signed cheque along with your bank passbook copy.",
        "Candidates are required to provide a cancelled or blank cheque for payroll verification.",
        "A blank cheque must be submitted as a security deposit guarantee.",
    ],
)
def test_blank_cheque_references_do_not_trigger_sensitive_info_text(
    clean_base_payload, cheque_phrase
):
    clean_base_payload["credentials_requested"] = "no"
    clean_base_payload["offer_text"] = cheque_phrase + " Standard onboarding procedure."

    result = assess_offer(clean_base_payload)

    cred_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] in (INDICATOR_SENSITIVE_CREDENTIALS, INDICATOR_SENSITIVE_INFO_TEXT)
    ]
    assert len(cred_inds) == 0
    assert result.risk_score == 0


# ===========================================================================
# 16. Stage 3.1 Precision Corrections: Canonical Severities (Weak for Urgency and Stipend)
# ===========================================================================

def test_high_pressure_urgency_and_unrealistic_stipend_have_weak_severity(clean_base_payload):
    from app.engine.indicators import INDICATOR_DEFINITIONS

    assert INDICATOR_DEFINITIONS[INDICATOR_HIGH_PRESSURE_URGENCY].severity == SEVERITY_WEAK
    assert INDICATOR_DEFINITIONS[INDICATOR_UNREALISTIC_STIPEND].severity == SEVERITY_WEAK

    # Test emitted urgency indicator severity
    clean_base_payload["offer_text"] = (
        "Offer expires in 2 hours. Respond within 2 hours or your seat will be cancelled."
    )
    res_urgency = assess_offer(clean_base_payload)
    assert res_urgency.warning_indicators[0]["code"] == INDICATOR_HIGH_PRESSURE_URGENCY
    assert res_urgency.warning_indicators[0]["severity"] == SEVERITY_WEAK

    # Test emitted unrealistic stipend indicator severity
    clean_base_payload["offer_text"] = (
        "Guaranteed stipend of Rs. 60,000 per month with no skills or experience required. "
        "Simple typing work from home."
    )
    res_stipend = assess_offer(clean_base_payload)
    assert res_stipend.warning_indicators[0]["code"] == INDICATOR_UNREALISTIC_STIPEND
    assert res_stipend.warning_indicators[0]["severity"] == SEVERITY_WEAK


# ===========================================================================
# 17. Stage 3.1 Precision Corrections: Hardened Verification Finding Ingestion
# ===========================================================================

def test_verification_ingestion_accepts_valid_domain_mismatch(clean_base_payload):
    findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "score_contribution": 20,
            "severity": SEVERITY_MODERATE,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Domain staffing-agency.com does not match acmetech.com",
            "explanation": "Custom valid explanation.",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 20
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_DOMAIN_MISMATCH
    assert ind["score_contribution"] == 20
    assert ind["severity"] == SEVERITY_MODERATE
    assert ind["finding_status"] == FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT


def test_verification_ingestion_accepts_valid_public_webmail(clean_base_payload):
    findings = [
        {
            "code": INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
            "score_contribution": 15,
            "severity": SEVERITY_WEAK,
            "finding_status": FINDING_STATUS_INDEPENDENTLY_VERIFIED,
            "supporting_evidence": "recruiter@gmail.com",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 15
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL
    assert ind["score_contribution"] == 15
    assert ind["severity"] == SEVERITY_WEAK
    assert ind["finding_status"] == FINDING_STATUS_INDEPENDENTLY_VERIFIED


@pytest.mark.parametrize("arbitrary_score", [50, 10, -20, 0, 100])
def test_verification_ingestion_rejects_arbitrary_scores(clean_base_payload, arbitrary_score):
    findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "score_contribution": arbitrary_score,
            "severity": SEVERITY_MODERATE,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Domain mismatch observed",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


@pytest.mark.parametrize("invalid_severity", ["Critical", "Weak", "Severe", "Low"])
def test_verification_ingestion_rejects_incorrect_severity_for_domain_mismatch(
    clean_base_payload, invalid_severity
):
    findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "score_contribution": 20,
            "severity": invalid_severity,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Domain mismatch observed",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


@pytest.mark.parametrize(
    "invalid_status",
    [FINDING_STATUS_USER_REPORTED, FINDING_STATUS_DETECTED_IN_TEXT, "UNKNOWN_STATUS"],
)
def test_verification_ingestion_rejects_incorrect_finding_status(
    clean_base_payload, invalid_status
):
    findings = [
        {
            "code": INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
            "score_contribution": 15,
            "severity": SEVERITY_WEAK,
            "finding_status": invalid_status,
            "supporting_evidence": "recruiter@gmail.com",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_verification_interface_cannot_inject_fee_upfront_demand(clean_base_payload):
    findings = [
        {
            "code": INDICATOR_FEE_UPFRONT_DEMAND,
            "score_contribution": 65,
            "severity": SEVERITY_CRITICAL,
            "finding_status": FINDING_STATUS_USER_REPORTED,
            "supporting_evidence": "Injected fee demand",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_verification_interface_cannot_inject_sensitive_credentials(clean_base_payload):
    findings = [
        {
            "code": INDICATOR_SENSITIVE_CREDENTIALS,
            "score_contribution": 65,
            "severity": SEVERITY_CRITICAL,
            "finding_status": FINDING_STATUS_USER_REPORTED,
            "supporting_evidence": "Injected credential demand",
        }
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_verification_interface_rejects_duplicate_findings(clean_base_payload):
    findings = [
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "score_contribution": 20,
            "severity": SEVERITY_MODERATE,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "First domain mismatch notice",
        },
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "score_contribution": 20,
            "severity": SEVERITY_MODERATE,
            "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
            "supporting_evidence": "Duplicate domain mismatch notice",
        },
    ]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    # Only one accepted; score must be 20, not 40
    assert result.risk_score == 20
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["supporting_evidence"] == "First domain mismatch notice"


@pytest.mark.parametrize(
    "malformed_finding",
    [
        None,
        "not_a_dict_or_indicator",
        12345,
        {},
        {"code": None},
        {"code": "NON_EXISTENT_CODE"},
        {"code": INDICATOR_DOMAIN_MISMATCH, "supporting_evidence": ""},
        {"code": INDICATOR_DOMAIN_MISMATCH, "supporting_evidence": "   "},
        {"code": INDICATOR_DOMAIN_MISMATCH, "supporting_evidence": 123},
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "supporting_evidence": "Valid",
            "explanation": "",
        },
        {
            "code": INDICATOR_DOMAIN_MISMATCH,
            "supporting_evidence": "Valid",
            "check_availability": "UNAVAILABLE",
        },
    ],
)
def test_verification_interface_safely_rejects_malformed_entries(
    clean_base_payload, malformed_finding
):
    findings = [malformed_finding]
    result = assess_offer(clean_base_payload, verification_findings=findings)
    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


# ===========================================================================
# 18. Stage 3.1 Contradiction & Paid-Training Regression Scenarios
# ===========================================================================

def test_contradiction_case_a_structured_no_text_demands_payment(clean_base_payload):
    """Case A: Candidate selected 'no' for payment, but text explicitly demands fee.

    Expected: FEE_SUSPECTED_TEXT (+35) triggered, discrepancy preserved.
    """
    clean_base_payload["payment_requested"] = "no"
    clean_base_payload["offer_text"] = (
        "Congratulations on being selected. Candidates must pay a mandatory registration fee "
        "of Rs. 2,000 to secure the internship offer and begin orientation."
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 35
    assert result.risk_category == RISK_CATEGORY_POTENTIAL
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_FEE_SUSPECTED_TEXT
    assert ind["score_contribution"] == 35
    assert ind["finding_status"] == FINDING_STATUS_DETECTED_IN_TEXT
    assert "Discrepancy: Candidate reported no payment requested" in ind["supporting_evidence"]


def test_contradiction_case_b_structured_yes_text_says_no_payment(clean_base_payload):
    """Case B: Candidate selected 'yes' for payment, but text contains a no-fee statement.

    Expected: FEE_UPFRONT_DEMAND (+65) remains active. Text denial does not cancel
    the student-reported finding. Conflicting evidence context is preserved.
    """
    clean_base_payload["payment_requested"] = "yes"
    clean_base_payload["payment_amount"] = "₹2,500"
    clean_base_payload["payment_purpose"] = "registration"
    clean_base_payload["offer_text"] = (
        "This internship is completely free of cost. We never charge any fee or deposit. "
        "Welcome to the team!"
    )

    result = assess_offer(clean_base_payload)

    assert result.risk_score == 65
    assert result.risk_category == RISK_CATEGORY_HIGH
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_FEE_UPFRONT_DEMAND
    assert ind["score_contribution"] == 65
    assert ind["finding_status"] == FINDING_STATUS_USER_REPORTED
    # Conflicting context is preserved without duplicate fee penalty
    assert "conflicting no-fee statement" in ind["supporting_evidence"].lower()


def test_contradiction_case_c_clearly_disclosed_independent_paid_training(clean_base_payload):
    """Case C: Separately advertised educational programme with its own disclosed tuition.

    Expected: No FEE_SUSPECTED_TEXT indicator for that educational fee.
    """
    clean_base_payload["payment_requested"] = "no"
    clean_base_payload["offer_text"] = (
        "Acme Technologies offers merit-based internships with monthly stipends. "
        "Separately, our learning academy offers an independent educational training programme "
        "in Cloud Computing with a tuition fee of ₹15,000 for interested students. "
        "Enrollment in the independent training programme is completely optional and is not "
        "a condition for obtaining the internship."
    )

    result = assess_offer(clean_base_payload)

    fee_inds = [
        ind
        for ind in result.warning_indicators
        if ind["code"] in (INDICATOR_FEE_UPFRONT_DEMAND, INDICATOR_FEE_SUSPECTED_TEXT)
    ]
    assert len(fee_inds) == 0
    assert result.risk_score == 0
    assert result.risk_category == RISK_CATEGORY_LOW

