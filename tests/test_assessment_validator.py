"""Unit tests for standalone assessment input validation."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest

from app.validators import ValidationResult, validate_assessment_input


def _minimal_payload(**overrides: Any) -> dict[str, Any]:
    """Return a valid minimal assessment request payload with optional overrides."""
    payload: dict[str, Any] = {
        "company_name": "Acme Robotics Pvt Ltd",
        "internship_role": "Backend Engineering Intern",
        "offer_text": (
            "Congratulations on being shortlisted for the Backend Engineering Intern "
            "position. Please review the internship schedule and stipend terms."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    payload.update(overrides)
    return payload


def _complete_payload(**overrides: Any) -> dict[str, Any]:
    """Return a valid complete assessment request payload with optional overrides."""
    payload: dict[str, Any] = {
        "company_name": "  Acme Robotics Pvt Ltd  ",
        "company_website": "  https://careers.acmerobotics.in/internships  ",
        "recruiter_name": "  Priya Sharma  ",
        "recruiter_email": "  priya.sharma@acmerobotics.in  ",
        "internship_role": "  Backend Engineering Intern  ",
        "duration": "  12 weeks  ",
        "stipend": "  INR 15,000 per month  ",
        "offer_text": (
            "  Dear Candidate, you are offered a 12-week internship in our engineering "
            "team. Orientation starts next Monday.  "
        ),
        "payment_requested": "yes",
        "payment_amount": "  INR 1,500  ",
        "payment_purpose": "training",
        "payment_purpose_details": "  Training kit and portal onboarding fee  ",
        "credentials_requested": "not_sure",
        "personal_documents_requested": "yes",
    }
    payload.update(overrides)
    return payload


def test_valid_minimal_request_normalizes_optional_and_conditional_fields() -> None:
    payload = _minimal_payload()
    snapshot = deepcopy(payload)

    result = validate_assessment_input(payload)

    assert isinstance(result, ValidationResult)
    assert result.is_valid is True
    assert result.field_errors == {}
    assert result.cleaned_data is not None
    assert result.cleaned_data["company_name"] == "Acme Robotics Pvt Ltd"
    assert result.cleaned_data["internship_role"] == "Backend Engineering Intern"
    assert result.cleaned_data["payment_requested"] == "no"
    assert result.cleaned_data["credentials_requested"] == "no"
    assert result.cleaned_data["personal_documents_requested"] == "no"
    assert result.cleaned_data["company_website"] is None
    assert result.cleaned_data["recruiter_name"] is None
    assert result.cleaned_data["recruiter_email"] is None
    assert result.cleaned_data["duration"] is None
    assert result.cleaned_data["stipend"] is None
    assert result.cleaned_data["payment_amount"] is None
    assert result.cleaned_data["payment_purpose"] is None
    assert result.cleaned_data["payment_purpose_details"] is None
    assert "payment_required_for_opportunity" not in result.cleaned_data
    assert payload == snapshot


def test_valid_complete_request_trims_whitespace_and_preserves_values() -> None:
    result = validate_assessment_input(_complete_payload())

    assert result.is_valid is True
    assert result.field_errors == {}
    assert result.cleaned_data == {
        "company_name": "Acme Robotics Pvt Ltd",
        "company_website": "https://careers.acmerobotics.in/internships",
        "recruiter_name": "Priya Sharma",
        "recruiter_email": "priya.sharma@acmerobotics.in",
        "internship_role": "Backend Engineering Intern",
        "duration": "12 weeks",
        "stipend": "INR 15,000 per month",
        "offer_text": (
            "Dear Candidate, you are offered a 12-week internship in our engineering "
            "team. Orientation starts next Monday."
        ),
        "payment_requested": "yes",
        "payment_amount": "INR 1,500",
        "payment_purpose": "training",
        "payment_purpose_details": "Training kit and portal onboarding fee",
        "credentials_requested": "not_sure",
        "personal_documents_requested": "yes",
    }


def test_optional_fields_explicitly_none_are_accepted() -> None:
    payload = _minimal_payload(
        company_website=None,
        recruiter_name=None,
        recruiter_email=None,
        duration=None,
        stipend=None,
        payment_amount=None,
        payment_purpose=None,
        payment_purpose_details=None,
    )

    result = validate_assessment_input(payload)

    assert result.is_valid is True
    assert result.field_errors == {}
    assert result.cleaned_data is not None
    assert result.cleaned_data["company_website"] is None
    assert result.cleaned_data["payment_amount"] is None
    assert result.cleaned_data["payment_purpose"] is None
    assert result.cleaned_data["payment_purpose_details"] is None


@pytest.mark.parametrize(
    "missing_field",
    [
        "company_name",
        "internship_role",
        "offer_text",
        "payment_requested",
        "credentials_requested",
        "personal_documents_requested",
    ],
)
def test_missing_required_field_rejected(missing_field: str) -> None:
    payload = _minimal_payload()
    del payload[missing_field]

    result = validate_assessment_input(payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert missing_field in result.field_errors


def test_empty_object_reports_all_required_fields() -> None:
    result = validate_assessment_input({})

    assert result.is_valid is False
    assert result.cleaned_data is None
    for field in (
        "company_name",
        "internship_role",
        "offer_text",
        "payment_requested",
        "credentials_requested",
        "personal_documents_requested",
    ):
        assert field in result.field_errors


@pytest.mark.parametrize(
    "required_field",
    [
        "company_name",
        "internship_role",
        "offer_text",
        "payment_requested",
        "credentials_requested",
        "personal_documents_requested",
    ],
)
def test_none_required_field_rejected(required_field: str) -> None:
    result = validate_assessment_input(_minimal_payload(**{required_field: None}))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert required_field in result.field_errors


@pytest.mark.parametrize(
    ("field", "blank_value"),
    [
        ("company_name", ""),
        ("company_name", "   \t\n  "),
        ("internship_role", ""),
        ("internship_role", "   "),
        ("offer_text", ""),
        ("offer_text", " " * 35),
        ("payment_requested", ""),
        ("credentials_requested", "  "),
        ("personal_documents_requested", ""),
        ("company_website", ""),
        ("company_website", "   "),
        ("recruiter_name", ""),
        ("recruiter_name", "   "),
        ("recruiter_email", ""),
        ("recruiter_email", "   "),
        ("duration", ""),
        ("duration", "  \n "),
        ("stipend", ""),
        ("stipend", "   "),
    ],
)
def test_empty_or_whitespace_only_values_rejected(field: str, blank_value: str) -> None:
    result = validate_assessment_input(_minimal_payload(**{field: blank_value}))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert field in result.field_errors


@pytest.mark.parametrize("bad_payload", [None, [], "string", 123, True])
def test_non_dict_payload_rejected(bad_payload: Any) -> None:
    result = validate_assessment_input(bad_payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payload" in result.field_errors


@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("company_name", 12345),
        ("company_name", ["Acme"]),
        ("internship_role", True),
        ("offer_text", {"text": "offer"}),
        ("company_website", 404),
        ("recruiter_name", False),
        ("recruiter_email", ["hr@example.com"]),
        ("duration", 12),
        ("stipend", 15000),
        ("payment_requested", True),
        ("credentials_requested", 0),
        ("personal_documents_requested", ["no"]),
    ],
)
def test_invalid_data_types_rejected(field: str, bad_value: Any) -> None:
    result = validate_assessment_input(_minimal_payload(**{field: bad_value}))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert field in result.field_errors


@pytest.mark.parametrize("bad_choice", ["YES", "No", " yes ", "not_sure", "maybe", "unknown", ""])
def test_invalid_payment_requested_values_rejected(bad_choice: str) -> None:
    result = validate_assessment_input(_minimal_payload(payment_requested=bad_choice))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payment_requested" in result.field_errors


@pytest.mark.parametrize(
    "enum_field",
    ["credentials_requested", "personal_documents_requested"],
)
@pytest.mark.parametrize("bad_choice", ["YES", "No", "Not_Sure", " yes ", "maybe", "unknown", ""])
def test_invalid_ternary_enum_values_rejected(enum_field: str, bad_choice: str) -> None:
    result = validate_assessment_input(_minimal_payload(**{enum_field: bad_choice}))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert enum_field in result.field_errors


def test_payment_requested_rejects_not_sure_while_ternary_fields_accept_it() -> None:
    rejected = validate_assessment_input(_minimal_payload(payment_requested="not_sure"))
    assert rejected.is_valid is False
    assert rejected.cleaned_data is None
    assert "payment_requested" in rejected.field_errors

    accepted = validate_assessment_input(
        _minimal_payload(
            credentials_requested="not_sure",
            personal_documents_requested="not_sure",
        )
    )
    assert accepted.is_valid is True
    assert accepted.cleaned_data is not None
    assert accepted.cleaned_data["credentials_requested"] == "not_sure"
    assert accepted.cleaned_data["personal_documents_requested"] == "not_sure"


@pytest.mark.parametrize("choice", ["yes", "no", "not_sure"])
def test_valid_ternary_enum_choices_accepted(choice: str) -> None:
    payload = _minimal_payload(
        credentials_requested=choice,
        personal_documents_requested=choice,
    )

    result = validate_assessment_input(payload)

    assert result.is_valid is True
    assert result.cleaned_data is not None
    assert result.cleaned_data["credentials_requested"] == choice
    assert result.cleaned_data["personal_documents_requested"] == choice


@pytest.mark.parametrize(
    ("field", "valid_min", "valid_max", "too_short", "too_long"),
    [
        ("company_name", "AB", "C" * 150, "A", "C" * 151),
        ("internship_role", "QA", "R" * 120, "Q", "R" * 121),
        ("offer_text", "O" * 30, "O" * 10_000, "O" * 29, "O" * 10_001),
    ],
)
def test_required_string_length_boundaries(
    field: str,
    valid_min: str,
    valid_max: str,
    too_short: str,
    too_long: str,
) -> None:
    assert validate_assessment_input(_minimal_payload(**{field: valid_min})).is_valid is True
    assert validate_assessment_input(_minimal_payload(**{field: valid_max})).is_valid is True

    short_result = validate_assessment_input(_minimal_payload(**{field: too_short}))
    assert short_result.is_valid is False
    assert field in short_result.field_errors

    long_result = validate_assessment_input(_minimal_payload(**{field: too_long}))
    assert long_result.is_valid is False
    assert field in long_result.field_errors


def test_trimmed_length_used_for_boundaries() -> None:
    padded_too_short = validate_assessment_input(_minimal_payload(company_name="   A   "))
    assert padded_too_short.is_valid is False
    assert "company_name" in padded_too_short.field_errors

    padded_exact_max = validate_assessment_input(
        _minimal_payload(company_name=f"  {'X' * 150}  ")
    )
    assert padded_exact_max.is_valid is True
    assert padded_exact_max.cleaned_data is not None
    assert len(padded_exact_max.cleaned_data["company_name"]) == 150


@pytest.mark.parametrize(
    ("field", "max_len"),
    [
        ("recruiter_name", 100),
        ("duration", 50),
        ("stipend", 100),
    ],
)
def test_optional_string_length_boundaries(field: str, max_len: int) -> None:
    assert validate_assessment_input(_minimal_payload(**{field: "A"})).is_valid is True
    assert validate_assessment_input(_minimal_payload(**{field: "A" * max_len})).is_valid is True

    over = validate_assessment_input(_minimal_payload(**{field: "A" * (max_len + 1)}))
    assert over.is_valid is False
    assert field in over.field_errors


def test_website_and_email_max_length_boundaries() -> None:
    prefix = "https://example.com/"
    exact_255_url = prefix + ("a" * (255 - len(prefix)))
    too_long_256_url = exact_255_url + "b"

    assert len(exact_255_url) == 255
    assert validate_assessment_input(_minimal_payload(company_website=exact_255_url)).is_valid is True

    bad_url_res = validate_assessment_input(_minimal_payload(company_website=too_long_256_url))
    assert bad_url_res.is_valid is False
    assert "company_website" in bad_url_res.field_errors

    local_64 = "u" * 64
    domain_85 = f"{'d' * 40}.{'s' * 32}.example.com"
    exact_150_email = f"{local_64}@{domain_85}"
    too_long_151_email = f"{local_64}@a{domain_85}"

    assert len(exact_150_email) == 150
    assert len(too_long_151_email) == 151
    assert validate_assessment_input(_minimal_payload(recruiter_email=exact_150_email)).is_valid is True

    bad_email_res = validate_assessment_input(_minimal_payload(recruiter_email=too_long_151_email))
    assert bad_email_res.is_valid is False
    assert "recruiter_email" in bad_email_res.field_errors

    over_label_email = f"hr@{'x' * 64}.com"
    over_label_res = validate_assessment_input(_minimal_payload(recruiter_email=over_label_email))
    assert over_label_res.is_valid is False
    assert "recruiter_email" in over_label_res.field_errors


def test_conditional_payment_field_length_boundaries() -> None:
    base = {
        "payment_requested": "yes",
        "payment_amount": "1",
        "payment_purpose": "registration",
    }
    assert validate_assessment_input(_minimal_payload(**base)).is_valid is True

    max_valid = {
        **base,
        "payment_amount": "1" * 50,
        "payment_purpose_details": f"  {'D' * 200}  ",
    }
    max_result = validate_assessment_input(_minimal_payload(**max_valid))
    assert max_result.is_valid is True
    assert max_result.cleaned_data is not None
    assert len(max_result.cleaned_data["payment_purpose_details"]) == 200

    over_amount = validate_assessment_input(
        _minimal_payload(**{**base, "payment_amount": "1" * 51})
    )
    assert over_amount.is_valid is False
    assert "payment_amount" in over_amount.field_errors

    over_details = validate_assessment_input(
        _minimal_payload(**{**base, "payment_purpose_details": "D" * 201})
    )
    assert over_details.is_valid is False
    assert "payment_purpose_details" in over_details.field_errors


def test_unicode_and_hindi_text_accepted_across_fields() -> None:
    payload = _complete_payload(
        company_name="सफल टेक प्राइवेट लिमिटेड",
        recruiter_name="अमित कुमार",
        internship_role="सॉफ्टवेयर विकास प्रशिक्षु",
        duration="३ महीने",
        stipend="₹१५,००० प्रति माह",
        offer_text=(
            "प्रिय अभ्यर्थी, आपको हमारे सॉफ्टवेयर इंजीनियरिंग विभाग में तीन माह की "
            "इंटर्नशिप के लिए चुना गया है। कृपया विवरण जांचें।"
        ),
        payment_amount="₹१,५००",
        payment_purpose="training",
        payment_purpose_details="  प्रशिक्षण सामग्री एवं पोर्टल पंजीकरण शुल्क के लिए  ",
    )

    result = validate_assessment_input(payload)

    assert result.is_valid is True
    assert result.field_errors == {}
    assert result.cleaned_data is not None
    assert result.cleaned_data["company_name"] == "सफल टेक प्राइवेट लिमिटेड"
    assert (
        result.cleaned_data["payment_purpose_details"]
        == "प्रशिक्षण सामग्री एवं पोर्टल पंजीकरण शुल्क के लिए"
    )


@pytest.mark.parametrize(
    "valid_website",
    [
        "https://example.com",
        "http://example.org",
        "https://careers.example.co.in/apply?role=intern#top",
        "example.com",
        "sub.domain.edu.in:8443/internships",
    ],
)
def test_valid_website_syntax_formats_accepted(valid_website: str) -> None:
    result = validate_assessment_input(_minimal_payload(company_website=valid_website))

    assert result.is_valid is True
    assert result.cleaned_data is not None
    assert result.cleaned_data["company_website"] == valid_website


@pytest.mark.parametrize(
    "invalid_website",
    [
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
    ],
)
def test_invalid_website_syntax_rejected(invalid_website: str) -> None:
    result = validate_assessment_input(_minimal_payload(company_website=invalid_website))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "company_website" in result.field_errors


@pytest.mark.parametrize(
    "valid_email",
    [
        "hr@example.com",
        "recruiter.team+2026@careers.example.co.in",
        "a_b-c%1@sub.domain.org",
    ],
)
def test_valid_email_syntax_formats_accepted(valid_email: str) -> None:
    result = validate_assessment_input(_minimal_payload(recruiter_email=valid_email))

    assert result.is_valid is True
    assert result.cleaned_data is not None
    assert result.cleaned_data["recruiter_email"] == valid_email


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
    ],
)
def test_invalid_email_syntax_rejected(invalid_email: str) -> None:
    result = validate_assessment_input(_minimal_payload(recruiter_email=invalid_email))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "recruiter_email" in result.field_errors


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
def test_payment_yes_accepts_every_valid_payment_purpose(purpose: str) -> None:
    payload = _complete_payload(payment_purpose=purpose)

    result = validate_assessment_input(payload)

    assert result.is_valid is True
    assert result.field_errors == {}
    assert result.cleaned_data is not None
    assert result.cleaned_data["payment_requested"] == "yes"
    assert result.cleaned_data["payment_purpose"] == purpose


@pytest.mark.parametrize("missing_field", ["payment_amount", "payment_purpose"])
def test_payment_yes_requires_payment_amount_and_payment_purpose(missing_field: str) -> None:
    payload = _complete_payload()
    del payload[missing_field]

    result = validate_assessment_input(payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert missing_field in result.field_errors


@pytest.mark.parametrize("bad_amount", [None, "", "   ", 1500, True, ["1500"]])
def test_payment_yes_rejects_invalid_or_blank_payment_amount(bad_amount: Any) -> None:
    result = validate_assessment_input(_complete_payload(payment_amount=bad_amount))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payment_amount" in result.field_errors


@pytest.mark.parametrize(
    "bad_purpose",
    [
        None,
        "",
        "   ",
        "not_sure",
        "unclear_purpose",
        "mandatory_registration_fee",
        "Registration",
        " training ",
        "Custom free-text payment reason",
        123,
        False,
    ],
)
def test_payment_yes_rejects_invalid_payment_purpose_enum(bad_purpose: Any) -> None:
    result = validate_assessment_input(_complete_payload(payment_purpose=bad_purpose))

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payment_purpose" in result.field_errors


def test_payment_purpose_details_optional_omitted_or_none() -> None:
    omitted_payload = _complete_payload()
    del omitted_payload["payment_purpose_details"]
    omitted_result = validate_assessment_input(omitted_payload)
    assert omitted_result.is_valid is True
    assert omitted_result.cleaned_data is not None
    assert omitted_result.cleaned_data["payment_purpose_details"] is None

    none_result = validate_assessment_input(_complete_payload(payment_purpose_details=None))
    assert none_result.is_valid is True
    assert none_result.cleaned_data is not None
    assert none_result.cleaned_data["payment_purpose_details"] is None


def test_payment_purpose_details_supplied_and_trimmed() -> None:
    result = validate_assessment_input(
        _complete_payload(
            payment_purpose="other",
            payment_purpose_details="  Requested via WhatsApp before sending offer letter  ",
        )
    )

    assert result.is_valid is True
    assert result.cleaned_data is not None
    assert result.cleaned_data["payment_purpose"] == "other"
    assert (
        result.cleaned_data["payment_purpose_details"]
        == "Requested via WhatsApp before sending offer letter"
    )


@pytest.mark.parametrize("bad_details", ["", "   \t\n  ", 500, True, ["fee"]])
def test_payment_purpose_details_rejects_blank_and_invalid_types(bad_details: Any) -> None:
    result = validate_assessment_input(
        _complete_payload(payment_purpose_details=bad_details)
    )

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payment_purpose_details" in result.field_errors


@pytest.mark.parametrize(
    "payload",
    [
        _minimal_payload(payment_required_for_opportunity="no"),
        _complete_payload(payment_required_for_opportunity="yes"),
    ],
)
def test_obsolete_payment_required_for_opportunity_rejected(payload: dict[str, Any]) -> None:
    result = validate_assessment_input(payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "payment_required_for_opportunity" in result.field_errors


@pytest.mark.parametrize(
    ("stale_field", "stale_value"),
    [
        ("payment_amount", "500 INR"),
        ("payment_amount", ""),
        ("payment_purpose", "registration"),
        ("payment_purpose", "other"),
        ("payment_purpose", ""),
        ("payment_purpose_details", "Onboarding fee"),
        ("payment_purpose_details", "   "),
        ("payment_purpose_details", ""),
    ],
)
def test_payment_no_rejects_stale_conditional_fields(
    stale_field: str,
    stale_value: Any,
) -> None:
    payload = _minimal_payload(payment_requested="no", **{stale_field: stale_value})

    result = validate_assessment_input(payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert stale_field in result.field_errors


@pytest.mark.parametrize("credentials", ["yes", "no", "not_sure"])
@pytest.mark.parametrize("documents", ["yes", "no", "not_sure"])
def test_credentials_and_personal_documents_validated_independently(
    credentials: str,
    documents: str,
) -> None:
    payload = _minimal_payload(
        credentials_requested=credentials,
        personal_documents_requested=documents,
    )

    result = validate_assessment_input(payload)

    assert result.is_valid is True
    assert result.cleaned_data is not None
    assert result.cleaned_data["credentials_requested"] == credentials
    assert result.cleaned_data["personal_documents_requested"] == documents


def test_unexpected_unknown_keys_rejected_with_field_errors() -> None:
    payload = _minimal_payload(
        sensitive_info_requested="no",
        extra_flag=True,
    )

    result = validate_assessment_input(payload)

    assert result.is_valid is False
    assert result.cleaned_data is None
    assert "sensitive_info_requested" in result.field_errors
    assert "extra_flag" in result.field_errors
