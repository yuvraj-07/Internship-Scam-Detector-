"""Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset."""

import copy
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any
import unicodedata

# Approved matching result statuses
COMPANY_MATCH_LISTED = "LISTED_IN_REFERENCE_DATASET"
COMPANY_MATCH_NOT_FOUND = "NOT_FOUND_IN_REFERENCE_DATASET"
COMPANY_MATCH_UNABLE_TO_DETERMINE = "UNABLE_TO_DETERMINE"

VALID_COMPANY_MATCH_STATUSES = frozenset({
    COMPANY_MATCH_LISTED,
    COMPANY_MATCH_NOT_FOUND,
    COMPANY_MATCH_UNABLE_TO_DETERMINE,
})

# Match types
MATCH_TYPE_CANONICAL = "canonical"
MATCH_TYPE_ALIAS = "alias"

# Validation patterns
_CIN_RE = re.compile(r"^[UuLl][0-9]{5}[A-Za-z]{2}[0-9]{4}[A-Za-z]{3}[0-9]{6}$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DOMAIN_RE = re.compile(
    r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$"
)
_WHITESPACE_COLLAPSE_RE = re.compile(r"\s+")

DEFAULT_DATASET_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "known_companies.json"
)


class CompanyDatasetError(Exception):
    """Raised when the company reference dataset fails integrity or syntax validation."""


@dataclass
class CompanyMatchResult:
    """Structured result returned by the company verification service."""

    status: str
    matched_company_id: str | None = None
    match_type: str | None = None
    matched_name: str | None = None
    company_record: dict[str, Any] | None = None
    sources: list[dict[str, Any]] = field(default_factory=list)
    explanation: str = ""

    def to_dict(self) -> dict[str, Any]:
        """Convert result into a serializable dictionary."""
        return {
            "status": self.status,
            "matched_company_id": self.matched_company_id,
            "match_type": self.match_type,
            "matched_name": self.matched_name,
            "company_record": self.company_record,
            "sources": self.sources,
            "explanation": self.explanation,
        }


def normalize_company_name(name: Any) -> str:
    """Normalize company name strictly using Unicode NFC, whitespace trimming, and casefolding.

    Prohibitions:
    - Does NOT strip legal suffixes (e.g. 'Limited', 'Pvt Ltd').
    - Does NOT perform substring extraction.
    - Does NOT perform fuzzy matching or abbreviation expansion.
    """
    if not isinstance(name, str):
        return ""
    nfc_normalized = unicodedata.normalize("NFC", name)
    trimmed = nfc_normalized.strip()
    collapsed = _WHITESPACE_COLLAPSE_RE.sub(" ", trimmed)
    return collapsed.casefold()


def _validate_provenance_refs(
    source_ids: Any,
    item_label: str,
    company_id: str,
    required_supported_field: str,
    sources_by_id: dict[str, dict[str, Any]],
) -> None:
    """Validate that an alias or official domain cites at least one supporting source."""
    if not isinstance(source_ids, list) or len(source_ids) == 0:
        raise CompanyDatasetError(
            f"{item_label} in record '{company_id}' must provide a non-empty 'source_ids' list."
        )

    for sid in source_ids:
        if not isinstance(sid, str) or not sid.strip():
            raise CompanyDatasetError(
                f"{item_label} in record '{company_id}' contains an empty source ID."
            )
        if sid not in sources_by_id:
            raise CompanyDatasetError(
                f"{item_label} in record '{company_id}' references non-existent source_id '{sid}'."
            )
        supported_fields = sources_by_id[sid]["supports_fields"]
        if required_supported_field not in supported_fields:
            raise CompanyDatasetError(
                f"{item_label} in record '{company_id}' references source_id '{sid}' "
                f"which does not declare '{required_supported_field}' in supports_fields."
            )


def load_company_dataset(dataset_path: str | Path | None = None) -> dict[str, Any]:
    """Load and strictly validate the company reference dataset.

    Raises:
        CompanyDatasetError: If file is missing, JSON is invalid, or schema/integrity fails.
    """
    resolved_path = Path(dataset_path or DEFAULT_DATASET_PATH).resolve()

    if not resolved_path.is_file():
        raise CompanyDatasetError(
            f"Company reference dataset file not found at: {resolved_path}"
        )

    try:
        with open(resolved_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
    except json.JSONDecodeError as err:
        raise CompanyDatasetError(
            f"Invalid JSON syntax in company dataset '{resolved_path}': {err}"
        ) from err
    except Exception as err:
        raise CompanyDatasetError(
            f"Failed to read company dataset file '{resolved_path}': {err}"
        ) from err

    if not isinstance(raw_data, dict):
        raise CompanyDatasetError(
            "Company dataset top-level structure must be a JSON object."
        )

    # 1. Top-level metadata validation
    required_top_keys = {
        "schema_version",
        "dataset_name",
        "jurisdiction",
        "last_updated_on",
        "coverage_note",
        "records",
    }
    missing_top = required_top_keys - set(raw_data.keys())
    if missing_top:
        raise CompanyDatasetError(
            f"Company dataset missing required top-level keys: {sorted(missing_top)}"
        )

    for text_key in ("schema_version", "dataset_name", "jurisdiction", "coverage_note"):
        if not isinstance(raw_data[text_key], str) or not raw_data[text_key].strip():
            raise CompanyDatasetError(
                f"Company dataset '{text_key}' must be a non-empty string."
            )

    if not isinstance(raw_data["last_updated_on"], str) or not _DATE_RE.match(
        raw_data["last_updated_on"]
    ):
        raise CompanyDatasetError(
            "Company dataset 'last_updated_on' must be a valid ISO date (YYYY-MM-DD)."
        )

    records = raw_data["records"]
    if not isinstance(records, list):
        raise CompanyDatasetError("Company dataset 'records' must be a list.")

    # 2. Record-level validation and collision checks
    seen_company_ids: set[str] = set()
    normalized_canonical_names: dict[str, str] = {}
    normalized_aliases: dict[str, str] = {}

    for idx, record in enumerate(records):
        if not isinstance(record, dict):
            raise CompanyDatasetError(f"Record at index {idx} must be a JSON object.")

        required_record_keys = {
            "company_id",
            "entity_type",
            "canonical_name",
            "identifiers",
            "aliases",
            "official_domains",
            "sources",
            "last_reviewed_on",
        }
        missing_rec_keys = required_record_keys - set(record.keys())
        if missing_rec_keys:
            raise CompanyDatasetError(
                f"Record at index {idx} missing required fields: {sorted(missing_rec_keys)}"
            )

        company_id = record["company_id"]
        if not isinstance(company_id, str) or not company_id.strip():
            raise CompanyDatasetError(
                f"Record at index {idx} has invalid or empty 'company_id'."
            )
        if company_id in seen_company_ids:
            raise CompanyDatasetError(
                f"Duplicate 'company_id' detected: '{company_id}'."
            )
        seen_company_ids.add(company_id)

        if record["entity_type"] != "Company":
            raise CompanyDatasetError(
                f"Record '{company_id}' entity_type must be 'Company', got '{record['entity_type']}'."
            )

        canonical_name = record["canonical_name"]
        if not isinstance(canonical_name, str) or not canonical_name.strip():
            raise CompanyDatasetError(
                f"Record '{company_id}' canonical_name cannot be empty."
            )

        norm_canonical = normalize_company_name(canonical_name)
        if not norm_canonical:
            raise CompanyDatasetError(
                f"Record '{company_id}' canonical_name is invalid."
            )

        if norm_canonical in normalized_canonical_names:
            conflicting_id = normalized_canonical_names[norm_canonical]
            raise CompanyDatasetError(
                f"Duplicate canonical name '{canonical_name}' in record '{company_id}' "
                f"collides with record '{conflicting_id}'."
            )
        if norm_canonical in normalized_aliases:
            conflicting_id = normalized_aliases[norm_canonical]
            raise CompanyDatasetError(
                f"Canonical name '{canonical_name}' in record '{company_id}' collides with "
                f"alias in record '{conflicting_id}'."
            )
        normalized_canonical_names[norm_canonical] = company_id

        if not isinstance(record["last_reviewed_on"], str) or not _DATE_RE.match(
            record["last_reviewed_on"]
        ):
            raise CompanyDatasetError(
                f"Record '{company_id}' has invalid 'last_reviewed_on' date format."
            )

        # Sources validation
        sources = record["sources"]
        if not isinstance(sources, list) or len(sources) == 0:
            raise CompanyDatasetError(
                f"Record '{company_id}' must contain a non-empty 'sources' list."
            )

        sources_by_id: dict[str, dict[str, Any]] = {}
        for s_idx, source in enumerate(sources):
            if not isinstance(source, dict):
                raise CompanyDatasetError(
                    f"Source {s_idx} in record '{company_id}' must be an object."
                )

            required_source_keys = {
                "source_id",
                "publisher",
                "title",
                "source_type",
                "url",
                "retrieved_on",
                "supports_fields",
            }
            missing_source_keys = required_source_keys - set(source.keys())
            if missing_source_keys:
                raise CompanyDatasetError(
                    f"Source {s_idx} in record '{company_id}' missing keys: {sorted(missing_source_keys)}"
                )

            source_id = source["source_id"]
            if not isinstance(source_id, str) or not source_id.strip():
                raise CompanyDatasetError(
                    f"Invalid 'source_id' in record '{company_id}'."
                )
            if source_id in sources_by_id:
                raise CompanyDatasetError(
                    f"Duplicate 'source_id' '{source_id}' within record '{company_id}'."
                )

            for field_name in ("publisher", "title", "source_type"):
                if not isinstance(source[field_name], str) or not source[field_name].strip():
                    raise CompanyDatasetError(
                        f"Empty source {field_name} in record '{company_id}'."
                    )

            url = source["url"]
            if not isinstance(url, str) or not url.startswith("https://"):
                raise CompanyDatasetError(
                    f"Source URL '{url}' in record '{company_id}' must be a secure HTTPS URL."
                )

            if not isinstance(source["retrieved_on"], str) or not _DATE_RE.match(
                source["retrieved_on"]
            ):
                raise CompanyDatasetError(
                    f"Source '{source_id}' in record '{company_id}' has invalid 'retrieved_on' date."
                )

            if "data_as_of" in source and source["data_as_of"] is not None:
                if not isinstance(source["data_as_of"], str) or not _DATE_RE.match(
                    source["data_as_of"]
                ):
                    raise CompanyDatasetError(
                        f"Source '{source_id}' in record '{company_id}' has invalid 'data_as_of' date."
                    )

            supports_fields = source["supports_fields"]
            if not isinstance(supports_fields, list) or len(supports_fields) == 0:
                raise CompanyDatasetError(
                    f"Source '{source_id}' in record '{company_id}' must have non-empty 'supports_fields'."
                )
            if not all(isinstance(sf, str) and sf.strip() for sf in supports_fields):
                raise CompanyDatasetError(
                    f"Source '{source_id}' in record '{company_id}' has invalid entries in 'supports_fields'."
                )

            sources_by_id[source_id] = source

        # Identifiers validation (CIN and optional exchange tickers)
        identifiers = record["identifiers"]
        if not isinstance(identifiers, dict):
            raise CompanyDatasetError(
                f"Record '{company_id}' identifiers must be an object."
            )
        if "cin" in identifiers and identifiers["cin"] is not None:
            cin = identifiers["cin"]
            if not isinstance(cin, str) or not _CIN_RE.match(cin):
                raise CompanyDatasetError(
                    f"Record '{company_id}' has invalid CIN syntax: '{cin}'."
                )
        if "exchange_tickers" in identifiers and identifiers["exchange_tickers"] is not None:
            tickers = identifiers["exchange_tickers"]
            if not isinstance(tickers, dict) or len(tickers) == 0:
                raise CompanyDatasetError(
                    f"Record '{company_id}' exchange_tickers must be a non-empty object."
                )
            for exch, symbol in tickers.items():
                if not isinstance(exch, str) or not exch.strip():
                    raise CompanyDatasetError(
                        f"Record '{company_id}' has invalid exchange key in exchange_tickers."
                    )
                if not isinstance(symbol, str) or not symbol.strip():
                    raise CompanyDatasetError(
                        f"Record '{company_id}' has invalid ticker symbol for exchange '{exch}'."
                    )

        # Registration details validation
        reg_details = record.get("registration_details")
        if reg_details is not None:
            if not isinstance(reg_details, dict):
                raise CompanyDatasetError(
                    f"Record '{company_id}' registration_details must be an object."
                )
            if "incorporation_year" in reg_details and reg_details["incorporation_year"] is not None:
                year = reg_details["incorporation_year"]
                if not isinstance(year, int) or isinstance(year, bool) or not (1800 <= year <= 2100):
                    raise CompanyDatasetError(
                        f"Record '{company_id}' has invalid incorporation_year: '{year}'."
                    )
            if "incorporation_date" in reg_details and reg_details["incorporation_date"] is not None:
                inc_date = reg_details["incorporation_date"]
                if not isinstance(inc_date, str) or not _DATE_RE.match(inc_date):
                    raise CompanyDatasetError(
                        f"Record '{company_id}' has invalid incorporation_date format: '{inc_date}'."
                    )

        # Official domains validation
        official_domains = record["official_domains"]
        if not isinstance(official_domains, list):
            raise CompanyDatasetError(
                f"Record '{company_id}' official_domains must be a list."
            )
        for d_idx, domain_entry in enumerate(official_domains):
            if not isinstance(domain_entry, dict):
                raise CompanyDatasetError(
                    f"Official domain {d_idx} in record '{company_id}' must be an object."
                )
            domain_val = domain_entry.get("domain")
            if not isinstance(domain_val, str) or not _DOMAIN_RE.match(domain_val):
                raise CompanyDatasetError(
                    f"Official domain {d_idx} in record '{company_id}' has invalid domain '{domain_val}'."
                )
            pub_url = domain_entry.get("published_url")
            if not isinstance(pub_url, str) or not pub_url.startswith("https://"):
                raise CompanyDatasetError(
                    f"Official domain '{domain_val}' in record '{company_id}' must have an HTTPS published_url."
                )
            designation = domain_entry.get("designation")
            if not isinstance(designation, str) or not designation.strip():
                raise CompanyDatasetError(
                    f"Official domain '{domain_val}' in record '{company_id}' must have a non-empty designation."
                )
            _validate_provenance_refs(
                source_ids=domain_entry.get("source_ids"),
                item_label=f"Official domain '{domain_val}'",
                company_id=company_id,
                required_supported_field="official_domains",
                sources_by_id=sources_by_id,
            )

        # Aliases validation
        aliases = record["aliases"]
        if not isinstance(aliases, list):
            raise CompanyDatasetError(
                f"Record '{company_id}' aliases must be a list."
            )

        record_alias_norms: set[str] = set()
        for a_idx, alias in enumerate(aliases):
            if not isinstance(alias, dict):
                raise CompanyDatasetError(
                    f"Alias {a_idx} in record '{company_id}' must be an object."
                )
            if "name" not in alias or not isinstance(alias["name"], str) or not alias["name"].strip():
                raise CompanyDatasetError(
                    f"Alias {a_idx} in record '{company_id}' must have a non-empty name."
                )
            if (
                "alias_type" not in alias
                or not isinstance(alias["alias_type"], str)
                or not alias["alias_type"].strip()
            ):
                raise CompanyDatasetError(
                    f"Alias {a_idx} in record '{company_id}' must have an alias_type."
                )
            _validate_provenance_refs(
                source_ids=alias.get("source_ids"),
                item_label=f"Alias '{alias['name']}'",
                company_id=company_id,
                required_supported_field="aliases",
                sources_by_id=sources_by_id,
            )

            norm_alias = normalize_company_name(alias["name"])
            if not norm_alias:
                raise CompanyDatasetError(
                    f"Alias '{alias['name']}' in record '{company_id}' normalized to empty string."
                )
            if norm_alias in record_alias_norms:
                raise CompanyDatasetError(
                    f"Duplicate alias '{alias['name']}' within record '{company_id}'."
                )
            if norm_alias in normalized_canonical_names:
                conflicting_id = normalized_canonical_names[norm_alias]
                raise CompanyDatasetError(
                    f"Alias '{alias['name']}' in record '{company_id}' collides with "
                    f"canonical name of record '{conflicting_id}'."
                )
            if norm_alias in normalized_aliases:
                conflicting_id = normalized_aliases[norm_alias]
                raise CompanyDatasetError(
                    f"Alias collision: '{alias['name']}' in record '{company_id}' "
                    f"collides with alias in record '{conflicting_id}'."
                )

            record_alias_norms.add(norm_alias)
            normalized_aliases[norm_alias] = company_id

    return raw_data


class CompanyVerifier:
    """Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset."""

    def __init__(self, dataset_path: str | Path | None = None) -> None:
        self.dataset_path = dataset_path or DEFAULT_DATASET_PATH
        self._dataset: dict[str, Any] | None = None
        self._canonical_index: dict[str, dict[str, Any]] = {}
        self._alias_index: dict[str, tuple[dict[str, Any], str]] = {}
        self._load_error: str | None = None
        self._load_and_index()

    def _load_and_index(self) -> None:
        """Attempt to load and index dataset. Store error safely if load fails."""
        try:
            self._dataset = load_company_dataset(self.dataset_path)
            for record in self._dataset["records"]:
                norm_canonical = normalize_company_name(record["canonical_name"])
                self._canonical_index[norm_canonical] = record
                for alias in record["aliases"]:
                    norm_alias = normalize_company_name(alias["name"])
                    self._alias_index[norm_alias] = (record, alias["name"])
            self._load_error = None
        except Exception as err:
            self._dataset = None
            self._canonical_index = {}
            self._alias_index = {}
            self._load_error = str(err)

    @property
    def is_loaded(self) -> bool:
        """Return True if dataset loaded and validated successfully."""
        return self._dataset is not None and self._load_error is None

    @property
    def record_count(self) -> int:
        """Return number of valid loaded company records."""
        if not self._dataset:
            return 0
        return len(self._dataset.get("records", []))

    def verify(self, company_name: Any = None) -> CompanyMatchResult:
        """Determine whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset."""
        # 1. Check for missing, empty, whitespace-only, or invalid input type
        if not isinstance(company_name, str) or not company_name.strip():
            return CompanyMatchResult(
                status=COMPANY_MATCH_UNABLE_TO_DETERMINE,
                matched_company_id=None,
                match_type=None,
                matched_name=None,
                company_record=None,
                sources=[],
                explanation=(
                    "Unable to determine company presence in the local reference dataset: "
                    "Company name was missing, empty, or not a valid string."
                ),
            )

        norm_input = normalize_company_name(company_name)
        if not norm_input:
            return CompanyMatchResult(
                status=COMPANY_MATCH_UNABLE_TO_DETERMINE,
                matched_company_id=None,
                match_type=None,
                matched_name=None,
                company_record=None,
                sources=[],
                explanation=(
                    "Unable to determine company presence in the local reference dataset: "
                    "Company name normalized to an empty string."
                ),
            )

        # 2. Check for dataset loading failure
        if not self.is_loaded:
            return CompanyMatchResult(
                status=COMPANY_MATCH_UNABLE_TO_DETERMINE,
                matched_company_id=None,
                match_type=None,
                matched_name=None,
                company_record=None,
                sources=[],
                explanation=(
                    "Unable to determine company presence in the local reference dataset: "
                    f"Reference dataset is unavailable or failed integrity validation ({self._load_error})."
                ),
            )

        # 3. Exact normalized canonical match
        if norm_input in self._canonical_index:
            record = self._canonical_index[norm_input]
            return CompanyMatchResult(
                status=COMPANY_MATCH_LISTED,
                matched_company_id=record["company_id"],
                match_type=MATCH_TYPE_CANONICAL,
                matched_name=record["canonical_name"],
                company_record=copy.deepcopy(record),
                sources=copy.deepcopy(record["sources"]),
                explanation=(
                    f"Company name '{record['canonical_name']}' matched an entry in the "
                    f"local reference dataset ({record['company_id']}). Note: A reference "
                    "dataset match indicates only that this name appears in the local reference "
                    "catalog; it does NOT establish legal legitimacy, domain ownership, current "
                    "operations, recruiter authorization, or internship authenticity."
                ),
            )

        # 4. Exact normalized alias match
        if norm_input in self._alias_index:
            record, original_alias = self._alias_index[norm_input]
            return CompanyMatchResult(
                status=COMPANY_MATCH_LISTED,
                matched_company_id=record["company_id"],
                match_type=MATCH_TYPE_ALIAS,
                matched_name=original_alias,
                company_record=copy.deepcopy(record),
                sources=copy.deepcopy(record["sources"]),
                explanation=(
                    f"Company name '{original_alias}' matched a documented alias for "
                    f"'{record['canonical_name']}' in the local reference dataset "
                    f"({record['company_id']}). Note: A reference dataset match indicates only "
                    "that this name appears in the local reference catalog; it does NOT establish "
                    "legal legitimacy, domain ownership, current operations, recruiter authorization, "
                    "or internship authenticity."
                ),
            )

        # 5. Not found in reference dataset
        cleaned_input = company_name.strip()
        return CompanyMatchResult(
            status=COMPANY_MATCH_NOT_FOUND,
            matched_company_id=None,
            match_type=None,
            matched_name=None,
            company_record=None,
            sources=[],
            explanation=(
                f"Company name '{cleaned_input}' was not found in the local reference dataset. "
                "Note: Absence from this small reference sample does not indicate fraud, "
                "illegitimacy, or non-existence."
            ),
        )


def verify_company(
    company_name: Any = None, dataset_path: str | Path | None = None
) -> CompanyMatchResult:
    """Determine whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset."""
    verifier = CompanyVerifier(dataset_path=dataset_path)
    return verifier.verify(company_name)
