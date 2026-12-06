"""Unit tests for Stage 4.2 — Offline Website Domain Verification Service."""

import socket
import urllib.request

import pytest

from app.engine import assess_offer
from app.validators.assessment_validator import _is_valid_website_syntax
from app.verifiers.domain_verifier import (
    DOMAIN_SYNTAX_INVALID,
    DOMAIN_SYNTAX_NOT_PROVIDED,
    DOMAIN_SYNTAX_VALID,
    WEBSITE_AUTHENTICITY_NOT_VERIFIED,
    DomainVerificationResult,
    DomainVerifier,
    verify_domain,
)


# ===========================================================================
# 1. Valid URL & Bare Hostname Extraction and Normalization
# ===========================================================================

@pytest.mark.parametrize(
    ("raw_website", "expected_hostname"),
    [
        ("https://acme.com", "acme.com"),
        ("http://acme.org", "acme.org"),
        ("https://www.acme.com/careers", "www.acme.com"),
        ("http://www.acme.com", "www.acme.com"),
        ("www.acme.com", "www.acme.com"),
        ("acme.com", "acme.com"),
        ("http://acme.com:8080/jobs", "acme.com"),
        ("https://careers.example.co.in/apply?role=intern#top", "careers.example.co.in"),
        ("sub.domain.edu.in:8443/internships", "sub.domain.edu.in"),
        ("acme.com?utm_source=portal#details", "acme.com"),
        ("acme.com:443/home", "acme.com"),
        ("https://acme.com:1", "acme.com"),
        ("https://acme.com:65535", "acme.com"),
        ("HTTPS://WWW.ACME.COM/Careers?Team=Eng", "www.acme.com"),
        ("   https://Acme.COM/About   ", "acme.com"),
        ("\tcareers.tata-tech.co.in\n", "careers.tata-tech.co.in"),
        ("a.co", "a.co"),
    ],
)
def test_valid_websites_and_hostnames_extracted_and_normalized(
    raw_website: str, expected_hostname: str
) -> None:
    res = verify_domain(raw_website)

    assert isinstance(res, DomainVerificationResult)
    assert res.domain_syntax == DOMAIN_SYNTAX_VALID
    assert res.hostname == expected_hostname
    assert res.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert "syntactically valid hostname was extracted" in res.explanation
    assert "have not been verified" in res.explanation

    serialized = res.to_dict()
    assert serialized == {
        "domain_syntax": DOMAIN_SYNTAX_VALID,
        "hostname": expected_hostname,
        "website_authenticity": WEBSITE_AUTHENTICITY_NOT_VERIFIED,
        "explanation": res.explanation,
    }


def test_subdomains_are_preserved_and_not_stripped() -> None:
    res = verify_domain("https://jobs.india.acme.co.in/openings")
    assert res.domain_syntax == DOMAIN_SYNTAX_VALID
    assert res.hostname == "jobs.india.acme.co.in"


# ===========================================================================
# 2. Missing, Null, Empty, and Whitespace-Only Inputs
# ===========================================================================

def test_missing_website_argument_returns_not_provided() -> None:
    res_func = verify_domain()
    assert res_func.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED
    assert res_func.hostname is None
    assert res_func.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert res_func.explanation == "No company website was provided."

    res_method = DomainVerifier().verify()
    assert res_method.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED
    assert res_method.hostname is None
    assert res_method.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED


@pytest.mark.parametrize("empty_input", [None, "", " ", "   ", "\t\n\r"])
def test_null_empty_or_whitespace_only_returns_not_provided(empty_input) -> None:
    res = verify_domain(empty_input)

    assert res.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED
    assert res.hostname is None
    assert res.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert res.to_dict() == {
        "domain_syntax": DOMAIN_SYNTAX_NOT_PROVIDED,
        "hostname": None,
        "website_authenticity": WEBSITE_AUTHENTICITY_NOT_VERIFIED,
        "explanation": "No company website was provided.",
    }


# ===========================================================================
# 3. Invalid URLs, Hostnames, Ports, Schemes, IPs, Userinfo, Types
# ===========================================================================

@pytest.mark.parametrize(
    "invalid_website",
    [
        # Trailing DNS root dot (consistent with Stage 2 validator rejection)
        "https://acme.com.",
        "acme.com.",
        # Malformed URL structures
        "ht!tp:///invalid",
        "https://",
        "http://",
        "https:///careers",
        "//acme.com",
        "notadomain",
        "localhost",
        "https://acme.com/path with spaces",
        "https://ac me.com",
        # Unsupported schemes
        "ftp://files.example.com",
        "javascript:alert(1)",
        "mailto:hr@acme.com",
        "file://acme.com/index.html",
        "data:text/html,hello",
        # Invalid ports
        "https://acme.com:",
        "https://acme.com:0",
        "https://acme.com:65536",
        "https://acme.com:99999",
        "https://acme.com:abc",
        "acme.com:99999",
        # Invalid hostname labels
        "https://-example.com",
        "https://example-.com",
        "https://example..com",
        "https://.example.com",
        "https://exa_mple.com",
        "https://example.123",
        "https://example.c",
        # User information / @ rejection
        "https://user:pass@acme.com",
        "https://user@acme.com",
        "hr@example.com",
        "https://acme.com/@profile",
        # Raw IP addresses (IPv4 and IPv6)
        "http://127.0.0.1",
        "https://127.0.0.1:8080/login",
        "192.168.1.1",
        "https://[::1]",
        "http://[2001:db8::1]/careers",
        "[2001:db8::1]",
    ],
)
def test_invalid_websites_return_invalid_status(invalid_website: str) -> None:
    res = verify_domain(invalid_website)

    assert res.domain_syntax == DOMAIN_SYNTAX_INVALID
    assert res.hostname is None
    assert res.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert "could not be extracted" in res.explanation


@pytest.mark.parametrize(
    "bad_type",
    [123, 3.14, True, False, ["https://acme.com"], {"url": "https://acme.com"}, object()],
)
def test_invalid_data_types_return_invalid_status(bad_type) -> None:
    res = verify_domain(bad_type)

    assert res.domain_syntax == DOMAIN_SYNTAX_INVALID
    assert res.hostname is None
    assert res.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED
    assert "must be a valid URL or hostname string" in res.explanation


def test_label_length_63_vs_64_boundary() -> None:
    valid_63 = f"{'a' * 63}.com"
    invalid_64 = f"https://{'a' * 64}.com"

    valid_res = verify_domain(f"https://{valid_63}")
    assert valid_res.domain_syntax == DOMAIN_SYNTAX_VALID
    assert valid_res.hostname == valid_63

    invalid_res = verify_domain(invalid_64)
    assert invalid_res.domain_syntax == DOMAIN_SYNTAX_INVALID
    assert invalid_res.hostname is None


def test_hostname_length_253_vs_254_and_url_255_boundaries() -> None:
    # Construct a 253-character bare hostname: 61 + 1 + 61 + 1 + 61 + 1 + 63 + 1 + 3 = 253
    host_253 = f"{'a' * 61}.{'b' * 61}.{'c' * 61}.{'d' * 63}.com"
    assert len(host_253) == 253
    res_253 = verify_domain(host_253)
    assert res_253.domain_syntax == DOMAIN_SYNTAX_VALID
    assert res_253.hostname == host_253

    # Construct a 254-character bare hostname (within MAX_WEBSITE_LENGTH=255, exceeds MAX_HOSTNAME_LENGTH=253)
    host_254 = f"{'a' * 62}.{'b' * 61}.{'c' * 61}.{'d' * 63}.com"
    assert len(host_254) == 254
    res_254 = verify_domain(host_254)
    assert res_254.domain_syntax == DOMAIN_SYNTAX_INVALID
    assert res_254.hostname is None

    # URL exactly 255 characters vs 256 characters
    prefix = "https://example.com/"
    url_255 = prefix + ("x" * (255 - len(prefix)))
    url_256 = url_255 + "y"
    assert len(url_255) == 255
    assert verify_domain(url_255).domain_syntax == DOMAIN_SYNTAX_VALID
    assert verify_domain(url_255).hostname == "example.com"
    assert verify_domain(url_256).domain_syntax == DOMAIN_SYNTAX_INVALID
    assert verify_domain(url_256).hostname is None


# ===========================================================================
# 4. Validator Parity, Authenticity Invariant, Network & Scoring Isolation
# ===========================================================================

@pytest.mark.parametrize(
    "sample",
    [
        "https://example.com",
        "http://example.org",
        "https://careers.example.co.in/apply?role=intern#top",
        "example.com",
        "sub.domain.edu.in:8443/internships",
        "ht!tp:///invalid",
        "javascript:alert(1)",
        "ftp://files.example.com",
        "notadomain",
        "localhost",
        "http://127.0.0.1",
        "hr@example.com",
        "https://example.com/path with spaces",
        "https://example.com:99999",
        "https://example..com",
        "https://-example.com",
        "https://example.123",
        "https://acme.com.",
    ],
)
def test_stage2_validator_and_domain_verifier_agree(sample: str) -> None:
    stage2_valid = _is_valid_website_syntax(sample)
    domain_res = verify_domain(sample)

    if stage2_valid:
        assert domain_res.domain_syntax == DOMAIN_SYNTAX_VALID
        assert domain_res.hostname is not None
    else:
        assert domain_res.domain_syntax == DOMAIN_SYNTAX_INVALID
        assert domain_res.hostname is None


def test_zero_outbound_network_activity(monkeypatch: pytest.MonkeyPatch) -> None:
    def _block_network(*args, **kwargs):
        raise AssertionError("Outbound network or DNS activity is strictly prohibited")

    monkeypatch.setattr(socket, "getaddrinfo", _block_network)
    monkeypatch.setattr(socket, "create_connection", _block_network)
    monkeypatch.setattr(urllib.request, "urlopen", _block_network)

    for candidate in ("https://www.acme.com/careers", "invalid!!", None, ""):
        res = verify_domain(candidate)
        assert res.website_authenticity == WEBSITE_AUTHENTICITY_NOT_VERIFIED


def test_no_scoring_indicator_generated_and_no_risk_points_added() -> None:
    # Domain verifier output is purely informational and emits no risk findings
    valid_res = verify_domain("https://acme.com")
    invalid_res = verify_domain("not-a-domain")
    missing_res = verify_domain(None)

    for res in (valid_res, invalid_res, missing_res):
        assert "risk_score" not in res.to_dict()
        assert "score_contribution" not in res.to_dict()

    # Clean offer with omitted vs provided website receives 0 risk points
    base_payload = {
        "company_name": "Acme Technologies Private Limited",
        "company_website": None,
        "recruiter_name": "HR Team",
        "recruiter_email": None,
        "internship_role": "Software Intern",
        "duration": "3 months",
        "stipend": "₹15,000",
        "offer_text": (
            "We are pleased to offer you an internship position as a Software Intern. "
            "Please review the attached offer details and respond by Friday."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    res_without_site = assess_offer(base_payload)
    res_with_site = assess_offer({**base_payload, "company_website": "https://acme.com"})

    assert res_without_site.risk_score == 0
    assert res_without_site.warning_indicators == []
    assert res_with_site.risk_score == 0
    assert res_with_site.warning_indicators == []
