"""Unit and cross-component integration tests for Stage 4.4 — VerificationService."""

import copy
import json
import socket
import urllib.request

import pytest

from app.engine import (
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    FINDING_STATUS_USER_REPORTED,
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    INDICATOR_SENSITIVE_CREDENTIALS,
    RiskEngine,
    assess_offer,
)
from app.services import (
    UnifiedAssessmentResult,
    VerificationService,
    run_verification_assessment,
)
from app.validators import validate_assessment_input
from app.verifiers import (
    COMPANY_MATCH_LISTED,
    COMPANY_MATCH_NOT_FOUND,
    COMPANY_MATCH_UNABLE_TO_DETERMINE,
    DOMAIN_RELATIONSHIP_MISMATCH,
    DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
    DOMAIN_RELATIONSHIP_RELATED,
    DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL,
    DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE,
    DOMAIN_SYNTAX_INVALID,
    DOMAIN_SYNTAX_NOT_PROVIDED,
    DOMAIN_SYNTAX_VALID,
    EMAIL_SYNTAX_INVALID,
    EMAIL_SYNTAX_NOT_PROVIDED,
    EMAIL_SYNTAX_VALID,
    PUBLIC_WEBMAIL_LISTED,
    PUBLIC_WEBMAIL_NOT_LISTED,
    PUBLIC_WEBMAIL_NOT_PROVIDED,
    PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE,
    WEBSITE_AUTHENTICITY_NOT_VERIFIED,
    CompanyMatchResult,
    CompanyVerifier,
    DomainVerificationResult,
    DomainVerifier,
    RecruiterVerificationResult,
    RecruiterVerifier,
)


def _make_cleaned_payload(**overrides):
    raw = {
        "company_name": "Tata Consultancy Services Limited",
        "company_website": "https://www.tcs.com/careers",
        "recruiter_name": "Ananya Rao",
        "recruiter_email": "ananya@tcs.com",
        "internship_role": "Software Engineering Intern",
        "duration": "3 months",
        "stipend": "₹20,000 / month",
        "offer_text": (
            "We are pleased to invite you for a 3-month Software Engineering Intern role "
            "after completing our technical interviews. Please review the terms."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    raw.update(overrides)
    validation = validate_assessment_input(raw)
    assert validation.is_valid, f"Test setup invalid: {validation.field_errors}"
    assert validation.cleaned_data is not None
    return validation.cleaned_data


# ===========================================================================
# 1. Core End-to-End Clean, Webmail, Unlisted, and Mismatch Scenarios
# ===========================================================================

def test_valid_listed_company_website_and_matching_recruiter_domain():
    payload = _make_cleaned_payload()
    result = run_verification_assessment(payload)

    assert isinstance(result, UnifiedAssessmentResult)
    assert result.risk_score == 0
    assert result.risk_category == "low"
    assert result.warning_indicators == []
    assert result.impersonation_notice is None

    company = result.verification_pillars["company_existence"]
    assert company["status"] == COMPANY_MATCH_LISTED
    assert company["matched_company_id"] == "comp_tcs_001"
    assert company["match_type"] == "canonical"
    assert company["matched_name"] == "Tata Consultancy Services Limited"
    assert len(company["sources"]) >= 1
    assert company["official_domains"][0]["domain"] == "tcs.com"
    assert "does NOT establish legal legitimacy" in company["details"]

    website = result.verification_pillars["website_identity"]
    assert website["domain_syntax"] == DOMAIN_SYNTAX_VALID
    assert website["hostname"] == "www.tcs.com"
    assert website["website_authenticity"] == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert website["domain_relationship"] == DOMAIN_RELATIONSHIP_RELATED

    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["email_syntax"] == EMAIL_SYNTAX_VALID
    assert recruiter["email_domain"] == "tcs.com"
    assert recruiter["provider_classification"] == PUBLIC_WEBMAIL_NOT_LISTED
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_RELATED
    assert recruiter["domain_comparison"] == "Corporate domain alignment observed"

    offer = result.verification_pillars["offer_credibility"]
    assert offer["status"] == "No Red Flags Detected"

    # Unverified checks still report offline limitations accurately
    unverified_names = {c["check"] for c in result.unverified_checks}
    assert "website_authenticity" in unverified_names
    assert "recruiter_employment_status" in unverified_names


def test_listed_company_with_public_webmail_recruiter():
    payload = _make_cleaned_payload(recruiter_email="hr.tcs.hiring@gmail.com")
    result = run_verification_assessment(payload)

    assert result.risk_score == 15
    assert result.risk_category == "low"
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL
    assert ind["score_contribution"] == 15
    assert ind["finding_status"] == FINDING_STATUS_INDEPENDENTLY_VERIFIED

    assert result.impersonation_notice is not None
    assert "Tata Consultancy Services Limited" in result.impersonation_notice
    assert "gmail.com" in result.impersonation_notice
    assert "does NOT establish legal legitimacy" in result.impersonation_notice


def test_unlisted_company_receives_no_risk_penalty():
    payload = _make_cleaned_payload(
        company_name="Emerging Innovators Private Limited",
        company_website="https://emerginginnovators.in",
        recruiter_email="talent@emerginginnovators.in",
    )
    result = run_verification_assessment(payload)

    assert result.verification_pillars["company_existence"]["status"] == COMPANY_MATCH_NOT_FOUND
    assert result.verification_pillars["company_existence"]["matched_company_id"] is None
    assert result.risk_score == 0
    assert result.risk_category == "low"
    assert result.warning_indicators == []


# ===========================================================================
# 2. Missing and Invalid Inputs Across Pillars
# ===========================================================================

def test_missing_company_name_handled_without_penalty():
    # Direct service call with missing company_name in dictionary
    payload = _make_cleaned_payload()
    payload["company_name"] = None

    result = run_verification_assessment(payload)

    company = result.verification_pillars["company_existence"]
    assert company["status"] == COMPANY_MATCH_UNABLE_TO_DETERMINE
    assert company["matched_company_id"] is None
    assert result.risk_score == 0
    assert any(
        c["check"] == "company_reference_lookup" and c["status"] == "NOT_PROVIDED"
        for c in result.unverified_checks
    )


def test_missing_website_handled_with_not_verified_authenticity():
    payload = _make_cleaned_payload(company_website=None)
    result = run_verification_assessment(payload)

    website = result.verification_pillars["website_identity"]
    assert website["domain_syntax"] == DOMAIN_SYNTAX_NOT_PROVIDED
    assert website["hostname"] is None
    assert website["website_authenticity"] == WEBSITE_AUTHENTICITY_NOT_VERIFIED

    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert result.risk_score == 0
    assert any(
        c["check"] == "company_website" and c["status"] == "NOT_PROVIDED"
        for c in result.unverified_checks
    )


def test_invalid_website_handled_safely_with_no_mismatch_penalty():
    payload = _make_cleaned_payload()
    payload["company_website"] = "ht!tp:///invalid-url"

    result = run_verification_assessment(payload)

    website = result.verification_pillars["website_identity"]
    assert website["domain_syntax"] == DOMAIN_SYNTAX_INVALID
    assert website["hostname"] is None
    assert website["website_authenticity"] == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert result.verification_pillars["recruiter_identity"]["domain_relationship"] == (
        DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    )
    assert result.risk_score == 0
    assert any(
        c["check"] == "company_website" and c["status"] == "UNABLE_TO_ASSESS"
        for c in result.unverified_checks
    )


def test_missing_recruiter_email_handled_without_penalty():
    payload = _make_cleaned_payload(recruiter_email=None)
    result = run_verification_assessment(payload)

    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["email_syntax"] == EMAIL_SYNTAX_NOT_PROVIDED
    assert recruiter["provider_classification"] == PUBLIC_WEBMAIL_NOT_PROVIDED
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert result.risk_score == 0
    assert any(
        c["check"] == "recruiter_email" and c["status"] == "NOT_PROVIDED"
        for c in result.unverified_checks
    )


def test_invalid_recruiter_email_handled_without_penalty():
    payload = _make_cleaned_payload()
    payload["recruiter_email"] = "not-an-email"

    result = run_verification_assessment(payload)

    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["email_syntax"] == EMAIL_SYNTAX_INVALID
    assert recruiter["provider_classification"] == PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert result.risk_score == 0
    assert any(
        c["check"] == "recruiter_email" and c["status"] == "UNABLE_TO_ASSESS"
        for c in result.unverified_checks
    )


# ===========================================================================
# 3. Domain Precedence, Parent/Child, Mismatch & Boundary Spoofing
# ===========================================================================

def test_public_webmail_precedence_suppresses_mismatch():
    payload = _make_cleaned_payload(
        company_name="Acme Corp",
        company_website="https://acme.com",
        recruiter_email="careers@outlook.com",
    )
    result = run_verification_assessment(payload)

    assert result.risk_score == 15
    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["provider_classification"] == PUBLIC_WEBMAIL_LISTED
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL
    assert [w["code"] for w in result.warning_indicators] == [INDICATOR_RECRUITER_PUBLIC_WEBMAIL]


def test_corporate_domain_mismatch_adds_20_points_and_impersonation_notice():
    payload = _make_cleaned_payload(
        company_name="Infosys Limited",
        company_website="https://www.infosys.com",
        recruiter_email="hiring@external-staffing.in",
    )
    result = run_verification_assessment(payload)

    assert result.risk_score == 20
    assert result.risk_category == "low"
    assert len(result.warning_indicators) == 1
    ind = result.warning_indicators[0]
    assert ind["code"] == INDICATOR_DOMAIN_MISMATCH
    assert ind["score_contribution"] == 20
    assert ind["finding_status"] == FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT
    assert result.impersonation_notice is not None
    assert "external-staffing.in" in result.impersonation_notice


def test_parent_child_domain_comparison_is_structurally_related():
    payload = _make_cleaned_payload(
        company_name="Acme Corp",
        company_website="https://acme.co.in",
        recruiter_email="internships@jobs.acme.co.in",
    )
    result = run_verification_assessment(payload)

    assert result.risk_score == 0
    assert result.warning_indicators == []
    assert result.verification_pillars["recruiter_identity"]["domain_relationship"] == (
        DOMAIN_RELATIONSHIP_RELATED
    )


def test_boundary_spoofed_domain_triggers_mismatch():
    payload = _make_cleaned_payload(
        company_name="Acme Corp",
        company_website="https://acme.com",
        recruiter_email="hr@notacme.com",
    )
    result = run_verification_assessment(payload)

    assert result.risk_score == 20
    assert result.verification_pillars["recruiter_identity"]["domain_relationship"] == (
        DOMAIN_RELATIONSHIP_MISMATCH
    )
    assert [w["code"] for w in result.warning_indicators] == [INDICATOR_DOMAIN_MISMATCH]


# ===========================================================================
# 4. Dataset Failure, Risk Isolation, Engine Parity & Malformed Data Safety
# ===========================================================================

def test_company_dataset_failure_reported_distinctly_as_unable_to_determine(tmp_path):
    broken_verifier = CompanyVerifier(dataset_path=tmp_path / "missing.json")
    service = VerificationService(company_verifier=broken_verifier)

    result = service.assess(_make_cleaned_payload())

    company = result.verification_pillars["company_existence"]
    assert company["status"] == COMPANY_MATCH_UNABLE_TO_DETERMINE
    assert company["status"] != COMPANY_MATCH_NOT_FOUND
    assert result.risk_score == 0
    assert any(
        c["check"] == "company_reference_lookup" and c["status"] == "UNAVAILABLE"
        for c in result.unverified_checks
    )


def test_public_webmail_dataset_failure_reported_safely(tmp_path):
    broken_recruiter = RecruiterVerifier(dataset_path=tmp_path / "missing_emails.json")
    service = VerificationService(recruiter_verifier=broken_recruiter)

    result = service.assess(_make_cleaned_payload(recruiter_email="priya@gmail.com"))

    recruiter = result.verification_pillars["recruiter_identity"]
    assert recruiter["provider_classification"] == PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE
    assert recruiter["domain_relationship"] == DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE
    assert result.risk_score == 0
    assert result.warning_indicators == []
    assert any(
        c["check"] == "public_webmail_classification" and c["status"] == "UNAVAILABLE"
        for c in result.unverified_checks
    )


def test_listed_company_match_does_not_discount_risk_score():
    payload = _make_cleaned_payload(
        company_name="Tata Consultancy Services Limited",
        company_website="https://www.tcs.com",
        recruiter_email="hr@tcs.com",
        payment_requested="yes",
        payment_amount="₹2,500",
        payment_purpose="registration",
        offer_text="Please pay Rs. 2,500 mandatory registration fee before onboarding.",
    )
    result = run_verification_assessment(payload)

    assert result.verification_pillars["company_existence"]["status"] == COMPANY_MATCH_LISTED
    assert result.risk_score == 65
    assert result.risk_category == "high"
    assert result.verification_pillars["offer_credibility"]["status"] == "Critical Red Flag"
    assert result.impersonation_notice is not None


def test_domain_verifier_invoked_exactly_once_per_assessment():
    class CountingDomainVerifier(DomainVerifier):
        def __init__(self):
            self.calls = 0

        def verify(self, company_website=None):
            self.calls += 1
            return super().verify(company_website)

    counting_domain = CountingDomainVerifier()
    service = VerificationService(domain_verifier=counting_domain)

    service.assess(_make_cleaned_payload())
    assert counting_domain.calls == 1


def test_duplicate_and_malformed_verification_findings_handled_safely():
    class StubRecruiterVerifier(RecruiterVerifier):
        def verify(self, recruiter_email=None, company_website=None, domain_result=None):
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain="agency.com",
                provider_classification=PUBLIC_WEBMAIL_NOT_LISTED,
                domain_relationship=DOMAIN_RELATIONSHIP_MISMATCH,
                verification_findings=[
                    # Valid finding #1
                    {
                        "code": INDICATOR_DOMAIN_MISMATCH,
                        "score_contribution": 20,
                        "severity": "Moderate",
                        "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
                        "supporting_evidence": "agency.com != tcs.com",
                        "explanation": "Domain differs structurally.",
                        "check_availability": "AVAILABLE",
                    },
                    # Duplicate canonical finding (should be ignored)
                    {
                        "code": INDICATOR_DOMAIN_MISMATCH,
                        "score_contribution": 20,
                        "severity": "Moderate",
                        "finding_status": FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
                        "supporting_evidence": "duplicate",
                        "explanation": "Duplicate.",
                        "check_availability": "AVAILABLE",
                    },
                    # Malformed: arbitrary score
                    {
                        "code": INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
                        "score_contribution": 99,
                        "severity": "Weak",
                        "finding_status": FINDING_STATUS_INDEPENDENTLY_VERIFIED,
                        "supporting_evidence": "tampered",
                    },
                    # Malformed: disallowed indicator code injection
                    {
                        "code": INDICATOR_FEE_UPFRONT_DEMAND,
                        "score_contribution": 65,
                        "severity": "Critical",
                        "finding_status": FINDING_STATUS_USER_REPORTED,
                        "supporting_evidence": "injected",
                    },
                    None,
                    "malformed-entry",
                ],
                unverified_checks=[],
                explanations={},
            )

    service = VerificationService(recruiter_verifier=StubRecruiterVerifier())
    result = service.assess(_make_cleaned_payload(recruiter_email="hr@agency.com"))

    assert result.risk_score == 20
    assert len(result.warning_indicators) == 1
    assert result.warning_indicators[0]["code"] == INDICATOR_DOMAIN_MISMATCH


def test_invalid_company_and_unavailable_domain_verifier_returns_handled_safely():
    class InvalidCompanyVerifier(CompanyVerifier):
        def verify(self, company_name=None):
            return CompanyMatchResult(status="UNRECOGNIZED_STATUS")

    class BrokenReturnDomainVerifier(DomainVerifier):
        def verify(self, company_website=None):
            return None  # Simulates unavailable domain check return

    service = VerificationService(
        company_verifier=InvalidCompanyVerifier(),
        domain_verifier=BrokenReturnDomainVerifier(),
    )
    result = service.assess(_make_cleaned_payload())

    assert result.verification_pillars["company_existence"]["status"] == (
        COMPANY_MATCH_UNABLE_TO_DETERMINE
    )
    website = result.verification_pillars["website_identity"]
    assert website["domain_syntax"] == "UNAVAILABLE"
    assert website["website_authenticity"] == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert result.risk_score == 0

    check_names = {c["check"] for c in result.unverified_checks}
    assert "company_reference_lookup" in check_names
    assert "company_website" in check_names


def test_unexpected_internal_programming_errors_propagate():
    class BuggyRiskEngine(RiskEngine):
        def assess(self, cleaned_data, verification_findings=None):
            raise RuntimeError("Simulated unexpected internal engine failure")

    service = VerificationService(risk_engine=BuggyRiskEngine())
    with pytest.raises(RuntimeError, match="Simulated unexpected internal engine failure"):
        service.assess(_make_cleaned_payload())

    with pytest.raises(TypeError, match="validated assessment dictionary"):
        service.assess("not-a-dict")  # type: ignore[arg-type]


def test_unverified_checks_deduplicated_and_separate_from_warnings():
    payload = _make_cleaned_payload(
        company_website=None,
        recruiter_email=None,
        credentials_requested="not_sure",
        personal_documents_requested="not_sure",
    )
    result = run_verification_assessment(payload)

    assert result.risk_score == 0
    assert result.warning_indicators == []

    check_names = [c["check"] for c in result.unverified_checks]
    # No duplicate check keys
    assert len(check_names) == len(set(check_names))
    assert set(check_names) >= {
        "company_website",
        "recruiter_email",
        "website_authenticity",
        "recruiter_employment_status",
        "credentials_requested",
        "personal_documents_requested",
    }


def test_final_score_and_category_match_risk_engine_directly():
    payload = _make_cleaned_payload(
        company_name="Tata Consultancy Services Limited",
        company_website="https://www.tcs.com",
        recruiter_email="scammer@gmail.com",
        payment_requested="yes",
        payment_amount="₹3,000",
        payment_purpose="registration",
        credentials_requested="yes",
    )
    unified = run_verification_assessment(payload)

    # Run independent components and compare score/category directly with RiskEngine
    recruiter_res = RecruiterVerifier().verify(
        recruiter_email="scammer@gmail.com",
        domain_result=DomainVerifier().verify("https://www.tcs.com"),
    )
    direct_engine = assess_offer(payload, verification_findings=recruiter_res.verification_findings)

    assert unified.risk_score == direct_engine.risk_score == 100
    assert unified.risk_category == direct_engine.risk_category == "high"
    assert unified.risk_label == direct_engine.risk_label
    assert unified.warning_indicators == direct_engine.warning_indicators


def test_unified_result_serializes_to_json_cleanly():
    payload = _make_cleaned_payload(recruiter_email="priya@gmail.com")
    result = run_verification_assessment(payload)
    data = result.to_dict()

    assert set(data.keys()) == {
        "assessment_id",
        "timestamp",
        "risk_score",
        "risk_category",
        "risk_label",
        "summary",
        "impersonation_notice",
        "score_disclaimer",
        "verification_pillars",
        "warning_indicators",
        "unverified_checks",
        "suppressed_indicators",
        "recommendations",
    }
    assert set(data["verification_pillars"].keys()) == {
        "company_existence",
        "website_identity",
        "recruiter_identity",
        "offer_credibility",
    }
    # Must round-trip through json.dumps cleanly
    serialized_json = json.dumps(data)
    assert isinstance(serialized_json, str)


def test_zero_outbound_network_activity(monkeypatch: pytest.MonkeyPatch):
    def _block_network(*args, **kwargs):
        raise AssertionError("Outbound network, DNS, MX, or HTTP activity is strictly prohibited")

    monkeypatch.setattr(socket, "getaddrinfo", _block_network)
    monkeypatch.setattr(socket, "create_connection", _block_network)
    monkeypatch.setattr(urllib.request, "urlopen", _block_network)

    run_verification_assessment(_make_cleaned_payload())
    run_verification_assessment(_make_cleaned_payload(recruiter_email="hr@gmail.com"))
    run_verification_assessment(_make_cleaned_payload(recruiter_email="hr@other.com"))
    run_verification_assessment(_make_cleaned_payload(company_website=None, recruiter_email=None))
