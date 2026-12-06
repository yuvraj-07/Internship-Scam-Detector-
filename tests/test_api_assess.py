"""API integration, error-handling, privacy, and architecture tests for POST /api/assess."""

import json
import logging
from pathlib import Path
import socket
import sqlite3
import urllib.request

import pytest

from app.engine import (
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    FINDING_STATUS_USER_REPORTED,
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    assess_offer,
)
from app.services import VerificationService
from app.validators import validate_assessment_input
from app.verifiers import (
    COMPANY_MATCH_LISTED,
    COMPANY_MATCH_NOT_FOUND,
    COMPANY_MATCH_UNABLE_TO_DETERMINE,
    CompanyVerifier,
    RecruiterVerifier,
    WEBSITE_AUTHENTICITY_NOT_VERIFIED,
)


def _valid_payload(**overrides):
    payload = {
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
    payload.update(overrides)
    return payload


# ===========================================================================
# 1. Request Handling: Valid, Empty, Malformed, Content-Type, Size Limit
# ===========================================================================

def test_assess_valid_complete_request_returns_200(client):
    resp = client.post("/api/assess", json=_valid_payload())
    assert resp.status_code == 200
    assert resp.is_json
    data = resp.get_json()

    expected_keys = {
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
    assert set(data.keys()) == expected_keys
    assert data["risk_score"] == 0
    assert data["risk_category"] == "low"
    assert data["verification_pillars"]["company_existence"]["status"] == COMPANY_MATCH_LISTED
    assert data["verification_pillars"]["website_identity"]["website_authenticity"] == (
        WEBSITE_AUTHENTICITY_NOT_VERIFIED
    )
    assert data["verification_pillars"]["offer_credibility"]["status"] == "No Red Flags Detected"
    assert "does not guarantee offer authenticity" in (
        data["verification_pillars"]["offer_credibility"]["details"]
    )


def test_assess_missing_body_returns_400_without_calling_service(client, monkeypatch):
    called = False

    def _fail_service(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("VerificationService should not be invoked")

    monkeypatch.setattr("app.routes.api.VerificationService", _fail_service)

    resp = client.post("/api/assess", data="", content_type="application/json")
    assert resp.status_code == 400
    assert resp.get_json() == {
        "error": {
            "code": "invalid_json",
            "message": "Request body is required and must be valid JSON.",
        }
    }
    assert called is False


def test_assess_empty_json_object_returns_400_with_field_errors(client, monkeypatch):
    called = False

    def _fail_service(*args, **kwargs):
        nonlocal called
        called = True
        raise AssertionError("VerificationService should not be invoked")

    monkeypatch.setattr("app.routes.api.VerificationService", _fail_service)

    resp = client.post("/api/assess", json={})
    assert resp.status_code == 400
    data = resp.get_json()
    assert data["error"]["code"] == "validation_error"
    field_errors = data["error"]["field_errors"]
    for required_field in (
        "company_name",
        "internship_role",
        "offer_text",
        "payment_requested",
        "credentials_requested",
        "personal_documents_requested",
    ):
        assert required_field in field_errors
    assert called is False


@pytest.mark.parametrize(
    "raw_body",
    [
        b"{malformed_json:",
        b'{"company_name": "Acme",',
        b"\xff\xfe\xfd",
    ],
)
def test_assess_malformed_json_or_bad_encoding_returns_400_sanitized(
    client, monkeypatch, raw_body
):
    monkeypatch.setattr(
        "app.routes.api.VerificationService",
        lambda *a, **k: pytest.fail("Service must not be invoked on malformed JSON"),
    )

    resp = client.post("/api/assess", data=raw_body, content_type="application/json")
    assert resp.status_code == 400
    data = resp.get_json()
    assert data == {
        "error": {
            "code": "invalid_json",
            "message": "Malformed JSON request body.",
        }
    }
    assert "Expecting" not in str(data)


@pytest.mark.parametrize("non_dict_json", ['["list"]', '"string"', "12345", "true", "null"])
def test_assess_non_object_json_returns_400(client, non_dict_json):
    resp = client.post("/api/assess", data=non_dict_json, content_type="application/json")
    assert resp.status_code == 400
    data = resp.get_json()
    assert data["error"]["code"] == "validation_error"
    assert "payload" in data["error"]["field_errors"]


@pytest.mark.parametrize(
    ("content_type", "body"),
    [
        ("text/plain", '{"company_name": "Acme"}'),
        ("application/x-www-form-urlencoded", "company_name=Acme"),
        ("multipart/form-data", {"company_name": "Acme"}),
        (None, "plain text body"),
    ],
)
def test_assess_non_json_content_type_returns_415_without_calling_service(
    client, monkeypatch, content_type, body
):
    monkeypatch.setattr(
        "app.routes.api.VerificationService",
        lambda *a, **k: pytest.fail("Service must not be invoked on unsupported content type"),
    )

    resp = client.post("/api/assess", data=body, content_type=content_type)
    assert resp.status_code == 415
    assert resp.get_json() == {
        "error": {
            "code": "unsupported_media_type",
            "message": "Content-Type must be application/json.",
        }
    }


def test_assess_oversized_request_over_1mb_returns_413_without_calling_service(
    client, monkeypatch
):
    monkeypatch.setattr(
        "app.routes.api.VerificationService",
        lambda *a, **k: pytest.fail("Service must not be invoked on oversized payload"),
    )

    # Exceeds configured 1 MB (1,048,576 bytes) limit
    huge_payload = json.dumps(_valid_payload(offer_text="A" * 1_050_000))
    assert len(huge_payload.encode("utf-8")) > 1_048_576

    resp = client.post("/api/assess", data=huge_payload, content_type="application/json")
    assert resp.status_code == 413
    assert resp.get_json() == {
        "error": {
            "code": "request_entity_too_large",
            "message": "The request payload exceeds the maximum allowed limit.",
        }
    }


@pytest.mark.parametrize(
    ("bad_overrides", "expected_error_field"),
    [
        ({"offer_text": "Too short"}, "offer_text"),
        ({"company_website": "ht!tp:///invalid"}, "company_website"),
        ({"recruiter_email": "invalid-email"}, "recruiter_email"),
        ({"payment_requested": "not_sure"}, "payment_requested"),
        ({"payment_requested": "yes"}, "payment_amount"),
        ({"payment_requested": "no", "payment_amount": "500"}, "payment_amount"),
        ({"unknown_field": "abc"}, "unknown_field"),
    ],
)
def test_assess_invalid_fields_and_conditional_payment_return_400(
    client, monkeypatch, bad_overrides, expected_error_field
):
    monkeypatch.setattr(
        "app.routes.api.VerificationService",
        lambda *a, **k: pytest.fail("Service must not be invoked on validation failure"),
    )

    payload = _valid_payload(**bad_overrides)
    resp = client.post("/api/assess", json=payload)
    assert resp.status_code == 400
    data = resp.get_json()
    assert data["error"]["code"] == "validation_error"
    assert expected_error_field in data["error"]["field_errors"]


# ===========================================================================
# 2. Integration with VerificationService, Serialization & Semantics
# ===========================================================================

def test_valid_request_reaches_verification_service_with_cleaned_data(client, monkeypatch):
    captured = {}
    real_service = VerificationService()

    class SpyService:
        def assess(self, cleaned_data):
            captured["cleaned_data"] = cleaned_data
            return real_service.assess(cleaned_data)

    monkeypatch.setattr("app.routes.api.VerificationService", SpyService)

    raw = _valid_payload(
        company_name="   Tata Consultancy Services Limited   ",
        duration="   ",
    )
    # Use valid omitted optional field rather than whitespace
    del raw["duration"]

    resp = client.post("/api/assess", json=raw)
    assert resp.status_code == 200
    assert captured["cleaned_data"]["company_name"] == "Tata Consultancy Services Limited"
    assert captured["cleaned_data"]["duration"] is None


def test_assess_listed_company_with_fee_and_webmail_matches_risk_engine_score(client):
    payload = _valid_payload(
        company_name="Tata Consultancy Services Limited",
        company_website="https://www.tcs.com",
        recruiter_email="priya.tcs.hr@gmail.com",
        payment_requested="yes",
        payment_amount="₹2,500",
        payment_purpose="registration",
        offer_text="You must pay Rs 2,500 mandatory registration fee before joining.",
    )
    resp = client.post("/api/assess", json=payload)
    assert resp.status_code == 200
    data = resp.get_json()

    # Fee (+65) + Public Webmail (+15) = 80; text fee deduplicated, DOMAIN_MISMATCH suppressed
    assert data["risk_score"] == 80
    assert data["risk_category"] == "high"
    assert [w["code"] for w in data["warning_indicators"]] == [
        INDICATOR_FEE_UPFRONT_DEMAND,
        INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    ]
    assert data["warning_indicators"][0]["finding_status"] == FINDING_STATUS_USER_REPORTED
    assert data["warning_indicators"][1]["finding_status"] == FINDING_STATUS_INDEPENDENTLY_VERIFIED
    assert data["impersonation_notice"] is not None
    assert "does NOT establish legal legitimacy" in data["impersonation_notice"]

    # Confirm direct RiskEngine parity
    cleaned = validate_assessment_input(payload).cleaned_data
    direct = assess_offer(
        cleaned,
        verification_findings=RecruiterVerifier().verify(
            recruiter_email="priya.tcs.hr@gmail.com",
            company_website="https://www.tcs.com",
        ).verification_findings,
    )
    assert data["risk_score"] == direct.risk_score
    assert data["risk_category"] == direct.risk_category


def test_assess_semantics_webmail_mismatch_and_unlisted_company(client):
    # Public webmail alone stays Low Concern (15)
    webmail_resp = client.post(
        "/api/assess",
        json=_valid_payload(company_name="Unknown Venture Pvt Ltd", recruiter_email="hr@gmail.com"),
    )
    assert webmail_resp.status_code == 200
    w_data = webmail_resp.get_json()
    assert w_data["risk_score"] == 15
    assert w_data["risk_category"] == "low"
    assert w_data["verification_pillars"]["company_existence"]["status"] == COMPANY_MATCH_NOT_FOUND

    # Corporate domain mismatch adds 20 (DERIVED_FROM_SUBMITTED_INPUT), not proof of impersonation
    mismatch_resp = client.post(
        "/api/assess",
        json=_valid_payload(
            company_name="Acme Corp",
            company_website="https://acme.com",
            recruiter_email="hr@notacme.com",
        ),
    )
    assert mismatch_resp.status_code == 200
    m_data = mismatch_resp.get_json()
    assert m_data["risk_score"] == 20
    assert len(m_data["warning_indicators"]) == 1
    assert m_data["warning_indicators"][0]["code"] == INDICATOR_DOMAIN_MISMATCH
    assert m_data["warning_indicators"][0]["finding_status"] == (
        FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT
    )

    # Missing optional website/email contributes 0 risk points and stays in unverified_checks
    minimal_resp = client.post(
        "/api/assess",
        json={
            "company_name": "Emerging Startup India",
            "internship_role": "Backend Intern",
            "offer_text": "We are pleased to offer you a Backend Intern role with our team.",
            "payment_requested": "no",
            "credentials_requested": "no",
            "personal_documents_requested": "no",
        },
    )
    assert minimal_resp.status_code == 200
    min_data = minimal_resp.get_json()
    assert min_data["risk_score"] == 0
    assert min_data["warning_indicators"] == []
    unverified_names = {c["check"] for c in min_data["unverified_checks"]}
    assert "company_website" in unverified_names
    assert "recruiter_email" in unverified_names


# ===========================================================================
# 3. Dataset Failures & Unexpected Internal Errors
# ===========================================================================

def test_dataset_failure_handled_safely_without_500_or_false_penalty(
    client, monkeypatch, tmp_path
):
    broken_service = VerificationService(
        company_verifier=CompanyVerifier(dataset_path=tmp_path / "missing_companies.json"),
        recruiter_verifier=RecruiterVerifier(dataset_path=tmp_path / "missing_emails.json"),
    )
    monkeypatch.setattr("app.routes.api.VerificationService", lambda: broken_service)

    resp = client.post(
        "/api/assess",
        json=_valid_payload(recruiter_email="priya@gmail.com"),
    )
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["verification_pillars"]["company_existence"]["status"] == (
        COMPANY_MATCH_UNABLE_TO_DETERMINE
    )
    assert data["risk_score"] == 0
    checks = {c["check"]: c["status"] for c in data["unverified_checks"]}
    assert checks["company_reference_lookup"] == "UNAVAILABLE"
    assert checks["public_webmail_classification"] == "UNAVAILABLE"


def test_unexpected_exception_returns_generic_500_without_leaking_details(client, monkeypatch):
    class ExplodingService:
        def assess(self, cleaned_data):
            raise RuntimeError("SECRET_INTERNAL_PATH /srv/app/db_secret.json leaked")

    monkeypatch.setattr("app.routes.api.VerificationService", ExplodingService)

    resp = client.post("/api/assess", json=_valid_payload())
    assert resp.status_code == 500
    assert resp.is_json
    data = resp.get_json()
    assert data == {
        "error": {
            "code": "internal_server_error",
            "message": "An internal server error occurred.",
        }
    }
    raw_text = resp.get_data(as_text=True)
    assert "SECRET_INTERNAL_PATH" not in raw_text
    assert "RuntimeError" not in raw_text
    assert "db_secret" not in raw_text


# ===========================================================================
# 4. Privacy-Conscious Logging, Zero Network, No DB & Health Preservation
# ===========================================================================

def test_privacy_conscious_logging_excludes_offer_text_and_personal_info(
    client, monkeypatch, caplog
):
    caplog.set_level(logging.DEBUG)

    sensitive_offer = "UNIQUE_OFFER_TEXT_DO_NOT_LOG transfer ₹9,999 OTP 123456 immediately"
    sensitive_email = "secret.recruiter.privacy@tcs.com"
    sensitive_name = "PrivateRecruiterNameXYZ"
    sensitive_amount = "₹9,999_SECRET_AMT"

    # 1. Valid request
    resp_ok = client.post(
        "/api/assess",
        json=_valid_payload(
            offer_text=sensitive_offer,
            recruiter_email=sensitive_email,
            recruiter_name=sensitive_name,
            payment_requested="yes",
            payment_amount=sensitive_amount,
            payment_purpose="equipment",
        ),
    )
    assert resp_ok.status_code == 200

    # 2. Invalid request
    resp_bad = client.post(
        "/api/assess",
        json={"offer_text": sensitive_offer, "recruiter_email": sensitive_email},
    )
    assert resp_bad.status_code == 400

    # 3. Unexpected 500 error carrying sensitive text inside exception string
    class LeakyExceptionService:
        def assess(self, cleaned_data):
            raise ValueError(f"Failure while processing {sensitive_offer} for {sensitive_email}")

    monkeypatch.setattr("app.routes.api.VerificationService", LeakyExceptionService)
    resp_err = client.post(
        "/api/assess",
        json=_valid_payload(
            offer_text=sensitive_offer,
            recruiter_email=sensitive_email,
            recruiter_name=sensitive_name,
        ),
    )
    assert resp_err.status_code == 500

    log_output = caplog.text
    for forbidden in (
        sensitive_offer,
        "UNIQUE_OFFER_TEXT_DO_NOT_LOG",
        sensitive_email,
        sensitive_name,
        sensitive_amount,
        "123456",
    ):
        assert forbidden not in log_output

    # Verify safe operational metadata WAS logged on 500 failure
    assert "/api/assess" in log_output
    assert "ValueError" in log_output


def test_assess_route_makes_zero_network_and_zero_database_calls(client, monkeypatch):
    def _block_network(*args, **kwargs):
        raise AssertionError("Outbound network, DNS, MX, or HTTP activity is strictly prohibited")

    def _block_db(*args, **kwargs):
        raise AssertionError("Database access is strictly prohibited")

    monkeypatch.setattr(socket, "getaddrinfo", _block_network)
    monkeypatch.setattr(socket, "create_connection", _block_network)
    monkeypatch.setattr(urllib.request, "urlopen", _block_network)
    monkeypatch.setattr(sqlite3, "connect", _block_db)

    project_root = Path(__file__).resolve().parent.parent
    db_files_before = set(project_root.rglob("*.db")) | set(project_root.rglob("*.sqlite*"))

    resp = client.post("/api/assess", json=_valid_payload(recruiter_email="hr@gmail.com"))
    assert resp.status_code == 200

    db_files_after = set(project_root.rglob("*.db")) | set(project_root.rglob("*.sqlite*"))
    assert db_files_after == db_files_before


def test_health_endpoint_and_method_not_allowed_preserved(client):
    health_resp = client.get("/api/health")
    assert health_resp.status_code == 200
    assert health_resp.get_json() == {"status": "ok"}

    wrong_method = client.get("/api/assess")
    assert wrong_method.status_code == 405
    assert wrong_method.get_json() == {
        "error": {
            "code": "method_not_allowed",
            "message": "The requested method is not allowed for this resource.",
        }
    }
