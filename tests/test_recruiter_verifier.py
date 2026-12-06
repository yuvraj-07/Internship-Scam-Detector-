"""Unit tests for Stage 4.3 — Recruiter Email Verification & Public-Webmail Dataset."""

import copy
import json
import socket
import urllib.request

import pytest

from app.engine import (
    CHECK_AVAILABILITY_AVAILABLE,
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    SEVERITY_MODERATE,
    SEVERITY_WEAK,
    assess_offer,
)
from app.validators.assessment_validator import _is_valid_email_syntax
from app.verifiers.domain_verifier import verify_domain
from app.verifiers.recruiter_verifier import (
    DOMAIN_RELATIONSHIP_MISMATCH,
    DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
    DOMAIN_RELATIONSHIP_RELATED,
    DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL,
    DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE,
    EMAIL_SYNTAX_INVALID,
    EMAIL_SYNTAX_NOT_PROVIDED,
    EMAIL_SYNTAX_VALID,
    PUBLIC_WEBMAIL_LISTED,
    PUBLIC_WEBMAIL_NOT_LISTED,
    PUBLIC_WEBMAIL_NOT_PROVIDED,
    PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE,
    PublicEmailDatasetError,
    RecruiterVerificationResult,
    RecruiterVerifier,
    load_public_email_dataset,
    verify_recruiter_email,
)


def _clean_offer_payload(**overrides):
    payload = {
        "company_name": "Acme Technologies Private Limited",
        "company_website": "https://acme.com",
        "recruiter_name": "Priya Sharma",
        "recruiter_email": "priya@acme.com",
        "internship_role": "Software Engineering Intern",
        "duration": "3 months",
        "stipend": "₹15,000 / month",
        "offer_text": (
            "We are pleased to offer you an internship position as a Software Engineering Intern. "
            "Please review the terms and reply by Friday."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    payload.update(overrides)
    return payload


# ===========================================================================
# 1. Public Email Provider Dataset Schema & Provenance
# ===========================================================================

def test_default_public_email_dataset_loads_with_four_providers():
    dataset = load_public_email_dataset()
    assert dataset["schema_version"] == "1.0.0"
    assert dataset["last_updated_on"] == "2026-11-27"
    assert len(dataset["providers"]) == 4

    providers_by_id = {p["provider_id"]: p for p in dataset["providers"]}
    assert set(providers_by_id.keys()) == {
        "prov_google_gmail",
        "prov_microsoft_personal",
        "prov_yahoo_mail",
        "prov_proton_mail",
    }

    all_domains = {
        d["domain"]
        for p in dataset["providers"]
        for d in p["domains"]
    }
    assert all_domains == {
        "gmail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "msn.com",
        "yahoo.com",
        "myyahoo.com",
        "yahoo.co.uk",
        "yahoo.fr",
        "proton.me",
        "protonmail.com",
        "pm.me",
        "protonmail.ch",
    }


# ===========================================================================
# 2. Public-Webmail Classification (All Starter Providers & Exclusions)
# ===========================================================================

@pytest.mark.parametrize(
    ("email", "expected_domain"),
    [
        # Google
        ("recruiter@gmail.com", "gmail.com"),
        # Microsoft personal email
        ("hr@outlook.com", "outlook.com"),
        ("hr@hotmail.com", "hotmail.com"),
        ("hr@live.com", "live.com"),
        ("hr@msn.com", "msn.com"),
        # Yahoo Mail
        ("talent@yahoo.com", "yahoo.com"),
        ("talent@myyahoo.com", "myyahoo.com"),
        ("talent@yahoo.co.uk", "yahoo.co.uk"),
        ("talent@yahoo.fr", "yahoo.fr"),
        # Proton Mail
        ("careers@proton.me", "proton.me"),
        ("careers@protonmail.com", "protonmail.com"),
        ("careers@pm.me", "pm.me"),
        ("careers@protonmail.ch", "protonmail.ch"),
    ],
)
def test_all_documented_public_provider_domains_classified(email: str, expected_domain: str):
    res = verify_recruiter_email(email)

    assert isinstance(res, RecruiterVerificationResult)
    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.email_domain == expected_domain
    assert res.provider_classification == PUBLIC_WEBMAIL_LISTED
    assert len(res.verification_findings) == 1

    finding = res.verification_findings[0]
    assert finding["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL
    assert finding["score_contribution"] == 15
    assert finding["severity"] == SEVERITY_WEAK
    assert finding["finding_status"] == FINDING_STATUS_INDEPENDENTLY_VERIFIED
    assert finding["check_availability"] == CHECK_AVAILABILITY_AVAILABLE
    assert "verifies only" in finding["explanation"].lower()
    assert "does not verify recruiter identity" in finding["explanation"].lower()


@pytest.mark.parametrize(
    "mixed_case_email",
    [
        "  Priya.HR@GMAIL.COM  ",
        "HR@Outlook.Com",
        "Careers@PROTONMAIL.CH",
        "Team@Yahoo.Co.Uk",
    ],
)
def test_mixed_case_email_domain_normalization(mixed_case_email: str):
    res = verify_recruiter_email(mixed_case_email)

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.email_domain == mixed_case_email.strip().split("@")[1].lower()
    assert res.provider_classification == PUBLIC_WEBMAIL_LISTED
    assert res.verification_findings[0]["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL


@pytest.mark.parametrize(
    "unlisted_email",
    [
        "hr@acme.com",
        "careers@custom-agency.org",
        "recruiter@mail.gmail.com",  # Subdomain must NOT match exact gmail.com
        "hr@sub.outlook.com",  # Subdomain must NOT match exact outlook.com
        "hr@proton.org",  # Unlisted domain
    ],
)
def test_unknown_and_subdomain_domains_not_classified_as_public_provider(unlisted_email: str):
    res = verify_recruiter_email(unlisted_email)

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.provider_classification == PUBLIC_WEBMAIL_NOT_LISTED
    assert res.verification_findings == []


# ===========================================================================
# 3. Email Syntax Handling, Stage 2 Compatibility, & Missing Inputs
# ===========================================================================

@pytest.mark.parametrize(
    "valid_email",
    [
        "hr@example.com",
        "recruiter.team+2026@careers.example.co.in",
        "a_b-c%1@sub.domain.org",
    ],
)
def test_stage2_valid_email_compatibility(valid_email: str):
    assert _is_valid_email_syntax(valid_email) is True
    res = verify_recruiter_email(valid_email)
    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.email_domain == valid_email.split("@")[1].lower()


@pytest.mark.parametrize(
    "invalid_email",
    [
        "invalid",
        "@example.com",
        "user@",
        "user@localhost",
        "user@127.0.0.1",
        "user..name@example.com",
        ".user@example.com",
        "user.@example.com",
        "user name@example.com",
        "a@b@example.com",
        "user@example..com",
        f"{'a' * 65}@example.com",
        "user@example.com.",
        "a" * 140 + "@example.com",  # Exceeds 150-char Stage 2 max length
    ],
)
def test_stage2_invalid_email_compatibility(invalid_email: str):
    res = verify_recruiter_email(invalid_email, company_website="https://example.com")

    if len(invalid_email) <= 150:
        assert _is_valid_email_syntax(invalid_email) is False

    assert res.email_syntax == EMAIL_SYNTAX_INVALID
    assert res.email_domain is None
    assert res.provider_classification == PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert res.verification_findings == []
    assert any(c["check"] == "recruiter_email" for c in res.unverified_checks)


@pytest.mark.parametrize("bad_type", [123, True, ["hr@acme.com"], {"email": "hr@acme.com"}])
def test_invalid_email_data_types_handled_safely(bad_type):
    res = verify_recruiter_email(bad_type, company_website="https://acme.com")
    assert res.email_syntax == EMAIL_SYNTAX_INVALID
    assert res.provider_classification == PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert res.verification_findings == []


@pytest.mark.parametrize("missing_email", [None, "", "   ", "\t\n"])
def test_missing_or_empty_email_returns_not_provided(missing_email):
    res = verify_recruiter_email(missing_email, company_website="https://acme.com")

    assert res.email_syntax == EMAIL_SYNTAX_NOT_PROVIDED
    assert res.email_domain is None
    assert res.provider_classification == PUBLIC_WEBMAIL_NOT_PROVIDED
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert res.verification_findings == []
    assert any(
        c["check"] == "recruiter_email" and c["status"] == "NOT_PROVIDED"
        for c in res.unverified_checks
    )


def test_missing_company_website_with_unlisted_email_adds_unverified_check():
    res = verify_recruiter_email("hr@acme.com", company_website=None)

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.provider_classification == PUBLIC_WEBMAIL_NOT_LISTED
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_NOT_COMPARABLE
    assert res.verification_findings == []
    assert any(
        c["check"] == "company_website" and c["status"] == "NOT_PROVIDED"
        for c in res.unverified_checks
    )


# ===========================================================================
# 4. Structural Domain Comparison & Boundary Safety
# ===========================================================================

@pytest.mark.parametrize(
    ("email", "website"),
    [
        ("hr@acme.com", "https://acme.com"),
        ("hr@jobs.acme.com", "https://acme.com"),
        ("hr@acme.com", "https://www.acme.com/careers"),
        ("hr@jobs.acme.co.in", "https://acme.co.in"),
        ("hr@acme.co.in", "https://careers.acme.co.in:8443/intern"),
        ("HR@JOBS.ACME.COM", "HTTPS://ACME.COM"),
    ],
)
def test_structurally_related_domains_produce_no_mismatch_finding(email: str, website: str):
    domain_res = verify_domain(website)
    res = verify_recruiter_email(email, domain_result=domain_res)

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.provider_classification == PUBLIC_WEBMAIL_NOT_LISTED
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_RELATED
    assert res.verification_findings == []


@pytest.mark.parametrize(
    ("email", "website"),
    [
        ("hr@notacme.com", "https://acme.com"),
        ("hr@acme.com", "https://notacme.com"),
        ("hr@other.co.in", "https://acme.co.in"),
        ("hr@staffing-agency.com", "https://acme.com/careers"),
        ("hr@fakeacme.in", "https://acme.in"),
    ],
)
def test_unrelated_and_boundary_spoofed_domains_emit_domain_mismatch(email: str, website: str):
    res = verify_recruiter_email(email, company_website=website)

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.provider_classification == PUBLIC_WEBMAIL_NOT_LISTED
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_MISMATCH
    assert len(res.verification_findings) == 1

    finding = res.verification_findings[0]
    assert finding["code"] == INDICATOR_DOMAIN_MISMATCH
    assert finding["score_contribution"] == 20
    assert finding["severity"] == SEVERITY_MODERATE
    assert finding["finding_status"] == FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT
    assert finding["check_availability"] == CHECK_AVAILABILITY_AVAILABLE

    exp_lower = finding["explanation"].lower()
    assert "differs structurally" in exp_lower
    assert "not recognized in the current public-webmail" in exp_lower
    assert "external recruitment agency or legitimate partner" in exp_lower
    assert "remain unverified" in exp_lower


# ===========================================================================
# 5. Public-Webmail Precedence Rule
# ===========================================================================

def test_public_webmail_suppresses_domain_mismatch_and_preserves_explanation():
    res = verify_recruiter_email(
        recruiter_email="priya.hr@gmail.com",
        company_website="https://www.acme.com/careers",
    )

    assert res.email_syntax == EMAIL_SYNTAX_VALID
    assert res.email_domain == "gmail.com"
    assert res.provider_classification == PUBLIC_WEBMAIL_LISTED
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL
    assert len(res.verification_findings) == 1
    assert res.verification_findings[0]["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL
    assert "suppressed by the public-webmail precedence rule" in res.explanations["domain_comparison"]


# ===========================================================================
# 6. Risk Engine Integration & Unverified Checks Separation
# ===========================================================================

def test_verification_findings_accepted_by_risk_engine():
    # Public webmail (+15)
    webmail_res = verify_recruiter_email("priya@gmail.com", "https://acme.com")
    engine_webmail = assess_offer(
        _clean_offer_payload(recruiter_email="priya@gmail.com"),
        verification_findings=webmail_res.verification_findings,
    )
    assert engine_webmail.risk_score == 15
    assert len(engine_webmail.warning_indicators) == 1
    assert engine_webmail.warning_indicators[0]["code"] == INDICATOR_RECRUITER_PUBLIC_WEBMAIL

    # Domain mismatch (+20)
    mismatch_res = verify_recruiter_email("hr@agency.com", "https://acme.com")
    engine_mismatch = assess_offer(
        _clean_offer_payload(recruiter_email="hr@agency.com"),
        verification_findings=mismatch_res.verification_findings,
    )
    assert engine_mismatch.risk_score == 20
    assert len(engine_mismatch.warning_indicators) == 1
    assert engine_mismatch.warning_indicators[0]["code"] == INDICATOR_DOMAIN_MISMATCH


def test_suppressed_mismatch_does_not_reach_risk_score():
    webmail_res = verify_recruiter_email("founder@proton.me", "https://acme.com")
    engine_res = assess_offer(
        _clean_offer_payload(recruiter_email="founder@proton.me"),
        verification_findings=webmail_res.verification_findings,
    )

    assert engine_res.risk_score == 15
    codes = [w["code"] for w in engine_res.warning_indicators]
    assert codes == [INDICATOR_RECRUITER_PUBLIC_WEBMAIL]
    assert INDICATOR_DOMAIN_MISMATCH not in codes


def test_unverified_checks_and_serialized_result_structure():
    res = verify_recruiter_email(recruiter_email=None, company_website=None)
    serialized = res.to_dict()

    assert set(serialized.keys()) == {
        "email_syntax",
        "email_domain",
        "provider_classification",
        "domain_relationship",
        "verification_findings",
        "unverified_checks",
        "explanations",
    }
    assert serialized["verification_findings"] == []
    unverified_names = {c["check"] for c in serialized["unverified_checks"]}
    assert "recruiter_email" in unverified_names
    assert "company_website" in unverified_names
    assert "recruiter_employment_status" in unverified_names


# ===========================================================================
# 7. Dataset Integrity & Error Isolation
# ===========================================================================

def test_malformed_json_raises_public_email_dataset_error(tmp_path):
    bad_file = tmp_path / "corrupt.json"
    bad_file.write_text("{bad_json: true,", encoding="utf-8")

    with pytest.raises(PublicEmailDatasetError, match="Invalid JSON syntax"):
        load_public_email_dataset(bad_file)


def test_missing_dataset_returns_unable_to_determine_never_not_listed(tmp_path):
    missing_path = tmp_path / "missing_providers.json"
    verifier = RecruiterVerifier(dataset_path=missing_path)
    assert not verifier.is_loaded

    res = verifier.verify("recruiter@gmail.com", "https://acme.com")
    assert res.provider_classification == PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE
    assert res.domain_relationship == DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE
    assert res.verification_findings == []
    assert any(
        c["check"] == "public_webmail_classification" and c["status"] == "UNAVAILABLE"
        for c in res.unverified_checks
    )


def test_duplicate_provider_domain_rejected(tmp_path):
    dataset = load_public_email_dataset()
    mutated = copy.deepcopy(dataset)
    mutated["providers"][1]["domains"].append({
        "domain": "gmail.com",
        "source_ids": [mutated["providers"][1]["sources"][0]["source_id"]],
    })

    bad_file = tmp_path / "dup_domain.json"
    bad_file.write_text(json.dumps(mutated), encoding="utf-8")

    with pytest.raises(PublicEmailDatasetError, match="Duplicate provider domain"):
        load_public_email_dataset(bad_file)


def test_invalid_source_reference_rejected(tmp_path):
    dataset = load_public_email_dataset()
    mutated = copy.deepcopy(dataset)
    mutated["providers"][0]["domains"][0]["source_ids"] = ["non_existent_source"]

    bad_file = tmp_path / "bad_src_ref.json"
    bad_file.write_text(json.dumps(mutated), encoding="utf-8")

    with pytest.raises(PublicEmailDatasetError, match="references non-existent source_id"):
        load_public_email_dataset(bad_file)


def test_source_without_domains_in_supports_fields_rejected(tmp_path):
    dataset = load_public_email_dataset()
    mutated = copy.deepcopy(dataset)
    mutated["providers"][0]["sources"][0]["supports_fields"] = ["provider_name"]

    bad_file = tmp_path / "bad_supports.json"
    bad_file.write_text(json.dumps(mutated), encoding="utf-8")

    with pytest.raises(PublicEmailDatasetError, match="does not declare 'domains' in supports_fields"):
        load_public_email_dataset(bad_file)


def test_insecure_http_source_url_rejected(tmp_path):
    dataset = load_public_email_dataset()
    mutated = copy.deepcopy(dataset)
    mutated["providers"][0]["sources"][0]["url"] = "http://support.google.com/mail/answer/19870"

    bad_file = tmp_path / "http_url.json"
    bad_file.write_text(json.dumps(mutated), encoding="utf-8")

    with pytest.raises(PublicEmailDatasetError, match="must be a secure HTTPS URL"):
        load_public_email_dataset(bad_file)


# ===========================================================================
# 8. Zero Network Activity Guarantee
# ===========================================================================

def test_zero_outbound_network_activity(monkeypatch: pytest.MonkeyPatch):
    def _block_network(*args, **kwargs):
        raise AssertionError("Outbound network, DNS, or MX activity is strictly prohibited")

    monkeypatch.setattr(socket, "getaddrinfo", _block_network)
    monkeypatch.setattr(socket, "create_connection", _block_network)
    monkeypatch.setattr(urllib.request, "urlopen", _block_network)

    verify_recruiter_email("priya@gmail.com", "https://acme.com")
    verify_recruiter_email("hr@agency.com", "https://acme.com")
    verify_recruiter_email("hr@acme.com", "https://acme.com")
    verify_recruiter_email(None, None)
