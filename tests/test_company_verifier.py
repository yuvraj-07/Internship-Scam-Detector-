"""Unit tests for Stage 4.1 / 4.1.1 — Company Reference Dataset and Verification Service."""

import copy
import json
import unicodedata

import pytest

from app.engine import assess_offer
from app.verifiers.company_verifier import (
    COMPANY_MATCH_LISTED,
    COMPANY_MATCH_NOT_FOUND,
    COMPANY_MATCH_UNABLE_TO_DETERMINE,
    MATCH_TYPE_ALIAS,
    MATCH_TYPE_CANONICAL,
    CompanyDatasetError,
    CompanyVerifier,
    load_company_dataset,
    verify_company,
)


# ===========================================================================
# 1. Dataset Loading, Top-Level Metadata & Starter Records Integrity
# ===========================================================================

def test_default_dataset_loads_successfully():
    dataset = load_company_dataset()
    assert isinstance(dataset, dict)
    assert dataset["schema_version"] == "1.0.0"
    assert dataset["dataset_name"] == "Indian Companies Reference Dataset"
    assert dataset["jurisdiction"] == "IN"
    assert dataset["last_updated_on"] == "2026-11-25"
    assert dataset["coverage_note"] == (
        "Small, manually curated reference sample of four Indian IT-sector companies. "
        "The dataset is non-exhaustive and does not represent overall company legitimacy "
        "or scam prevalence."
    )
    assert len(dataset["records"]) == 4


def test_four_starter_records_present_with_aligned_schema():
    dataset = load_company_dataset()
    records = {r["canonical_name"]: r for r in dataset["records"]}

    expected_canonical_names = {
        "Tata Consultancy Services Limited",
        "Infosys Limited",
        "HCL Technologies Limited",
        "Tech Mahindra Limited",
    }
    assert set(records.keys()) == expected_canonical_names

    required_keys = {
        "company_id",
        "entity_type",
        "canonical_name",
        "identifiers",
        "registration_details",
        "aliases",
        "official_domains",
        "sources",
        "last_reviewed_on",
    }
    for rec in dataset["records"]:
        assert required_keys.issubset(rec.keys())

    # Check CINs, exchange tickers, and incorporation details
    tcs = records["Tata Consultancy Services Limited"]
    assert tcs["company_id"] == "comp_tcs_001"
    assert tcs["identifiers"]["cin"] == "L22210MH1995PLC084781"
    assert tcs["registration_details"]["incorporation_year"] == 1995

    infy = records["Infosys Limited"]
    assert infy["company_id"] == "comp_infy_001"
    assert infy["identifiers"]["cin"] == "L85110KA1981PLC013115"
    assert infy["identifiers"]["exchange_tickers"] == {"nse": "INFY"}
    assert infy["registration_details"]["incorporation_date"] == "1981-07-02"

    hcl = records["HCL Technologies Limited"]
    assert hcl["company_id"] == "comp_hcl_001"
    assert hcl["identifiers"]["cin"] == "L74140DL1991PLC046369"
    assert hcl["registration_details"]["incorporation_date"] == "1991-11-12"

    techm = records["Tech Mahindra Limited"]
    assert techm["company_id"] == "comp_techm_001"
    assert techm["identifiers"]["cin"] == "L64200MH1986PLC041370"
    assert techm["identifiers"]["exchange_tickers"] == {"nse": "TECHM"}
    assert techm["registration_details"]["incorporation_year"] == 1986
    assert techm["aliases"] == []


def test_every_alias_and_official_domain_has_valid_supporting_source():
    dataset = load_company_dataset()
    for record in dataset["records"]:
        sources_by_id = {src["source_id"]: src for src in record["sources"]}
        assert len(sources_by_id) > 0

        for alias in record["aliases"]:
            assert len(alias["source_ids"]) > 0
            for sid in alias["source_ids"]:
                assert sid in sources_by_id
                assert "aliases" in sources_by_id[sid]["supports_fields"]

        assert len(record["official_domains"]) > 0
        for domain_entry in record["official_domains"]:
            assert len(domain_entry["source_ids"]) > 0
            assert "designation" in domain_entry
            assert domain_entry["published_url"].startswith("https://")
            for sid in domain_entry["source_ids"]:
                assert sid in sources_by_id
                assert "official_domains" in sources_by_id[sid]["supports_fields"]


# ===========================================================================
# 2. Canonical Name Matching
# ===========================================================================

@pytest.mark.parametrize(
    ("company_name", "expected_company_id"),
    [
        ("Tata Consultancy Services Limited", "comp_tcs_001"),
        ("Infosys Limited", "comp_infy_001"),
        ("HCL Technologies Limited", "comp_hcl_001"),
        ("Tech Mahindra Limited", "comp_techm_001"),
    ],
)
def test_canonical_name_matching(company_name, expected_company_id):
    verifier = CompanyVerifier()
    res = verifier.verify(company_name)

    assert res.status == COMPANY_MATCH_LISTED
    assert res.match_type == MATCH_TYPE_CANONICAL
    assert res.matched_company_id == expected_company_id
    assert res.matched_name == company_name
    assert res.company_record is not None
    assert res.company_record["company_id"] == expected_company_id
    assert len(res.sources) > 0
    assert "matched an entry in the local reference dataset" in res.explanation
    assert "does NOT establish legal legitimacy" in res.explanation


# ===========================================================================
# 3. Documented Alias Matching & Ticker/Ambiguous Exclusion Rules
# ===========================================================================

@pytest.mark.parametrize(
    ("alias_name", "expected_company_id", "expected_canonical"),
    [
        ("TCS", "comp_tcs_001", "Tata Consultancy Services Limited"),
        ("HCLTech", "comp_hcl_001", "HCL Technologies Limited"),
        ("HCL Technologies Ltd", "comp_hcl_001", "HCL Technologies Limited"),
        ("Infosys", "comp_infy_001", "Infosys Limited"),
        ("Infosys Consultants Private Limited", "comp_infy_001", "Infosys Limited"),
        ("Infosys Technologies Private Limited", "comp_infy_001", "Infosys Limited"),
        ("Infosys Technologies Limited", "comp_infy_001", "Infosys Limited"),
    ],
)
def test_documented_alias_matching(alias_name, expected_company_id, expected_canonical):
    res = verify_company(alias_name)

    assert res.status == COMPANY_MATCH_LISTED
    assert res.match_type == MATCH_TYPE_ALIAS
    assert res.matched_company_id == expected_company_id
    assert res.matched_name == alias_name
    assert res.company_record is not None
    assert res.company_record["canonical_name"] == expected_canonical
    assert len(res.sources) > 0
    assert "matched a documented alias" in res.explanation


@pytest.mark.parametrize(
    "excluded_name",
    [
        "INFY",
        "infy",
        "TECHM",
        "TechM",
        "techm",
        "HCL",
        "hcl",
        "HCL Tech",
        "hcl tech",
    ],
)
def test_exchange_tickers_and_ambiguous_names_do_not_match(excluded_name):
    res = verify_company(excluded_name)

    assert res.status == COMPANY_MATCH_NOT_FOUND
    assert res.matched_company_id is None
    assert res.match_type is None
    assert res.company_record is None


# ===========================================================================
# 4. Normalization: Case, Whitespace, Unicode
# ===========================================================================

def test_case_insensitive_matching():
    verifier = CompanyVerifier()

    res_lower = verifier.verify("tata consultancy services limited")
    assert res_lower.status == COMPANY_MATCH_LISTED
    assert res_lower.matched_company_id == "comp_tcs_001"

    res_upper = verifier.verify("INFOSYS LIMITED")
    assert res_upper.status == COMPANY_MATCH_LISTED
    assert res_upper.matched_company_id == "comp_infy_001"

    res_alias_lower = verifier.verify("tcs")
    assert res_alias_lower.status == COMPANY_MATCH_LISTED
    assert res_alias_lower.matched_company_id == "comp_tcs_001"

    res_hcltech_lower = verifier.verify("hcltech")
    assert res_hcltech_lower.status == COMPANY_MATCH_LISTED
    assert res_hcltech_lower.matched_company_id == "comp_hcl_001"


def test_leading_trailing_whitespace_normalization():
    verifier = CompanyVerifier()

    res_spaces = verifier.verify("   Tata Consultancy Services Limited   ")
    assert res_spaces.status == COMPANY_MATCH_LISTED

    res_tabs_newlines = verifier.verify("\t\nInfosys Limited\n\t")
    assert res_tabs_newlines.status == COMPANY_MATCH_LISTED


def test_repeated_internal_whitespace_normalization():
    verifier = CompanyVerifier()

    res = verifier.verify("Tata    Consultancy     Services     Limited")
    assert res.status == COMPANY_MATCH_LISTED
    assert res.matched_company_id == "comp_tcs_001"


def test_unicode_nfc_normalization():
    decomposed = unicodedata.normalize("NFD", "Infosys Limited")
    verifier = CompanyVerifier()
    res = verifier.verify(decomposed)
    assert res.status == COMPANY_MATCH_LISTED
    assert res.matched_company_id == "comp_infy_001"


# ===========================================================================
# 5. Non-Matching Similar Names & Legal Suffix Preservation
# ===========================================================================

@pytest.mark.parametrize(
    "similar_unlisted_name",
    [
        "Tata Consulting Services Limited",
        "Tata Consultancy Services",  # Omits 'Limited', not documented as an alias
        "Infosys Tech Limited",
        "Infosys Private Limited",
        "HCL Technologies",  # Omits 'Limited' or 'Ltd'
        "Tech Mahindra",  # Omits 'Limited'
        "Mahindra Tech Limited",
    ],
)
def test_similar_names_and_omitted_legal_suffixes_do_not_match(similar_unlisted_name):
    verifier = CompanyVerifier()
    res = verifier.verify(similar_unlisted_name)

    assert res.status == COMPANY_MATCH_NOT_FOUND
    assert res.matched_company_id is None
    assert res.match_type is None
    assert res.company_record is None
    assert "was not found in the local reference dataset" in res.explanation
    assert "does not indicate fraud" in res.explanation


# ===========================================================================
# 6. Unknown Valid Companies vs Missing/Invalid Input Classification
# ===========================================================================

@pytest.mark.parametrize(
    "unknown_company",
    [
        "Wipro Limited",
        "Acme Corp Global",
        "Larsen & Toubro Limited",
        "Reliance Industries Limited",
    ],
)
def test_unknown_valid_company_returns_not_found(unknown_company):
    res = verify_company(unknown_company)

    assert res.status == COMPANY_MATCH_NOT_FOUND
    assert res.matched_company_id is None
    assert res.company_record is None
    assert unknown_company in res.explanation


def test_missing_argument_returns_unable_to_determine():
    res_func = verify_company()
    assert res_func.status == COMPANY_MATCH_UNABLE_TO_DETERMINE
    assert res_func.matched_company_id is None
    assert res_func.company_record is None

    verifier = CompanyVerifier()
    res_method = verifier.verify()
    assert res_method.status == COMPANY_MATCH_UNABLE_TO_DETERMINE


@pytest.mark.parametrize(
    "invalid_input",
    [None, "", " ", "   ", "\t\n\r", 12345, 3.14, True, False, [], {}, object()],
)
def test_none_empty_whitespace_or_invalid_type_returns_unable_to_determine(invalid_input):
    res = verify_company(invalid_input)

    assert res.status == COMPANY_MATCH_UNABLE_TO_DETERMINE
    assert res.matched_company_id is None
    assert res.match_type is None
    assert res.company_record is None
    assert "was missing, empty, or not a valid string" in res.explanation


# ===========================================================================
# 7. Dataset Integrity Validation & Provenance Enforcement
# ===========================================================================

def test_missing_dataset_file_raises_company_dataset_error(tmp_path):
    missing_path = tmp_path / "non_existent.json"

    with pytest.raises(CompanyDatasetError, match="file not found"):
        load_company_dataset(missing_path)

    verifier = CompanyVerifier(dataset_path=missing_path)
    assert not verifier.is_loaded
    res = verifier.verify("Tata Consultancy Services Limited")
    assert res.status == COMPANY_MATCH_UNABLE_TO_DETERMINE
    assert "unavailable or failed integrity validation" in res.explanation


def test_malformed_json_raises_company_dataset_error(tmp_path):
    bad_json = tmp_path / "corrupt.json"
    bad_json.write_text("{malformed_json: true,", encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="Invalid JSON syntax"):
        load_company_dataset(bad_json)


def test_duplicate_company_id_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records.append(copy.deepcopy(dup_records[0]))
    dataset["records"] = dup_records

    bad_file = tmp_path / "dup_id.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="Duplicate 'company_id'"):
        load_company_dataset(bad_file)


def test_duplicate_canonical_name_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    new_record = copy.deepcopy(dup_records[0])
    new_record["company_id"] = "comp_tcs_dup"
    dup_records.append(new_record)
    dataset["records"] = dup_records

    bad_file = tmp_path / "dup_name.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="Duplicate canonical name"):
        load_company_dataset(bad_file)


def test_alias_collision_across_records_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[2]["aliases"].append({
        "name": "TCS",
        "alias_type": "colliding_alias",
        "source_ids": [dup_records[2]["sources"][1]["source_id"]],
    })
    dataset["records"] = dup_records

    bad_file = tmp_path / "alias_collision.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="Alias collision"):
        load_company_dataset(bad_file)


def test_alias_colliding_with_another_canonical_name_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["aliases"].append({
        "name": "Infosys Limited",
        "alias_type": "colliding_name",
        "source_ids": [dup_records[0]["sources"][0]["source_id"]],
    })
    dataset["records"] = dup_records

    bad_file = tmp_path / "alias_canonical_collision.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="collides with"):
        load_company_dataset(bad_file)


def test_invalid_source_reference_in_alias_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["aliases"][0]["source_ids"] = ["non_existent_source_id"]
    dataset["records"] = dup_records

    bad_file = tmp_path / "invalid_source_ref.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="references non-existent source_id"):
        load_company_dataset(bad_file)


def test_alias_referencing_source_without_aliases_in_supports_fields_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    # src_hcl_mgt7 does not list "aliases" in supports_fields
    dup_records[2]["aliases"][0]["source_ids"] = ["src_hcl_mgt7"]
    dataset["records"] = dup_records

    bad_file = tmp_path / "unsupported_alias_source.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="does not declare 'aliases' in supports_fields"):
        load_company_dataset(bad_file)


def test_invalid_source_reference_in_official_domain_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["official_domains"][0]["source_ids"] = ["non_existent_source_id"]
    dataset["records"] = dup_records

    bad_file = tmp_path / "invalid_domain_source.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="references non-existent source_id"):
        load_company_dataset(bad_file)


def test_official_domain_referencing_source_without_official_domains_in_supports_fields_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    # src_infy_faq does not list "official_domains" in supports_fields
    dup_records[1]["official_domains"][0]["source_ids"] = ["src_infy_faq"]
    dataset["records"] = dup_records

    bad_file = tmp_path / "unsupported_domain_source.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="does not declare 'official_domains' in supports_fields"):
        load_company_dataset(bad_file)


@pytest.mark.parametrize(
    "invalid_cin",
    [
        "INVALID_CIN",
        "L22210MH1995PLC",  # Too short
        "L22210MH1995PLC0847812",  # Too long
        "122210MH1995PLC084781",  # Starts with digit
        "L22210M91995PLC084781",  # Digit in state code
    ],
)
def test_invalid_cin_syntax_rejected(tmp_path, invalid_cin):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["identifiers"]["cin"] = invalid_cin
    dataset["records"] = dup_records

    bad_file = tmp_path / "invalid_cin.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="invalid CIN syntax"):
        load_company_dataset(bad_file)


@pytest.mark.parametrize("invalid_date", ["17-11-2026", "2026/11/17", "Nov 17, 2026", "invalid"])
def test_invalid_date_format_rejected(tmp_path, invalid_date):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["last_reviewed_on"] = invalid_date
    dataset["records"] = dup_records

    bad_file = tmp_path / "invalid_date.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="invalid 'last_reviewed_on'"):
        load_company_dataset(bad_file)


def test_insecure_http_source_url_rejected(tmp_path):
    dataset = load_company_dataset()
    dup_records = copy.deepcopy(dataset["records"])
    dup_records[0]["sources"][0]["url"] = "http://insecure-site.com/ar.pdf"
    dataset["records"] = dup_records

    bad_file = tmp_path / "insecure_url.json"
    bad_file.write_text(json.dumps(dataset), encoding="utf-8")

    with pytest.raises(CompanyDatasetError, match="must be a secure HTTPS URL"):
        load_company_dataset(bad_file)


# ===========================================================================
# 8. Risk Engine Isolation (No Discount, No Penalty)
# ===========================================================================

def test_unlisted_company_receives_no_score_penalty():
    payload = {
        "company_name": "Unlisted Unknown Startup Private Limited",
        "company_website": "https://unknownstartup.in",
        "recruiter_name": "Amit Kumar",
        "recruiter_email": "amit@unknownstartup.in",
        "internship_role": "Backend Intern",
        "duration": "2 months",
        "stipend": "₹15,000",
        "offer_text": (
            "We are pleased to offer you an internship position as a Backend Intern. "
            "Please review the attached terms and reply to confirm."
        ),
        "payment_requested": "no",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    result = assess_offer(payload)

    assert result.risk_score == 0
    assert len(result.warning_indicators) == 0


def test_listed_company_receives_no_score_discount():
    payload = {
        "company_name": "Tata Consultancy Services Limited",
        "company_website": "https://tcs.com",
        "recruiter_name": "Recruiter",
        "recruiter_email": "recruiter@tcs.com",
        "internship_role": "Developer Intern",
        "duration": "3 months",
        "stipend": "₹20,000",
        "offer_text": "Please pay registration fee of Rs. 2,500 to confirm your seat.",
        "payment_requested": "yes",
        "payment_amount": "₹2,500",
        "payment_purpose": "registration",
        "credentials_requested": "no",
        "personal_documents_requested": "no",
    }
    result = assess_offer(payload)

    assert result.risk_score == 65
    assert result.risk_category == "high"


# ===========================================================================
# 9. Result Serialization Contract (CompanyMatchResult.to_dict)
# ===========================================================================

def test_company_match_result_to_dict_exposes_official_domains_and_disclaimers():
    res = verify_company("Tata Consultancy Services Limited")
    serialized = res.to_dict()

    assert set(serialized.keys()) == {
        "status",
        "matched_company_id",
        "match_type",
        "matched_name",
        "company_record",
        "sources",
        "explanation",
    }
    assert serialized["status"] == COMPANY_MATCH_LISTED
    assert serialized["matched_company_id"] == "comp_tcs_001"
    assert serialized["match_type"] == MATCH_TYPE_CANONICAL
    assert serialized["matched_name"] == "Tata Consultancy Services Limited"

    record = serialized["company_record"]
    assert record is not None
    assert "domains" not in serialized
    assert "domains" not in record
    assert "official_domains" in record
    assert len(record["official_domains"]) == 1

    domain_entry = record["official_domains"][0]
    assert domain_entry["domain"] == "tcs.com"
    assert domain_entry["published_url"] == "https://www.tcs.com"
    assert "designation" in domain_entry
    assert domain_entry["source_ids"] == ["src_tcs_ar_2025_26"]
    assert serialized["sources"] == record["sources"]

    explanation_lower = serialized["explanation"].lower()
    assert "does not establish" in explanation_lower
    assert "legal legitimacy" in explanation_lower
    assert "domain ownership" in explanation_lower
    assert "current operations" in explanation_lower
    assert "recruiter authorization" in explanation_lower
    assert "internship authenticity" in explanation_lower
