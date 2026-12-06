"""Offline recruiter email analysis, public-webmail classification, and domain comparison."""

from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any

from app.engine.indicators import (
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    create_warning_indicator,
)
from app.engine.risk_engine import RiskEngine
from app.verifiers.domain_verifier import (
    DOMAIN_SYNTAX_INVALID,
    DOMAIN_SYNTAX_NOT_PROVIDED,
    DOMAIN_SYNTAX_VALID,
    DomainVerificationResult,
    _is_valid_hostname,
    verify_domain,
)

# Email syntax statuses
EMAIL_SYNTAX_VALID = "VALID"
EMAIL_SYNTAX_INVALID = "INVALID"
EMAIL_SYNTAX_NOT_PROVIDED = "NOT_PROVIDED"

# Public-webmail classification statuses
PUBLIC_WEBMAIL_LISTED = "LISTED_PUBLIC_WEBMAIL"
PUBLIC_WEBMAIL_NOT_LISTED = "NOT_LISTED_IN_REFERENCE_DATASET"
PUBLIC_WEBMAIL_NOT_PROVIDED = "NOT_PROVIDED"
PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE = "UNABLE_TO_DETERMINE"

# Domain relationship statuses
DOMAIN_RELATIONSHIP_RELATED = "STRUCTURALLY_RELATED"
DOMAIN_RELATIONSHIP_MISMATCH = "POTENTIAL_MISMATCH"
DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL = "SUPPRESSED_BY_PUBLIC_WEBMAIL"
DOMAIN_RELATIONSHIP_NOT_COMPARABLE = "NOT_COMPARABLE"
DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE = "UNABLE_TO_DETERMINE"

# Boundaries aligned with Stage 2 request validation
MAX_EMAIL_LENGTH = 150
MAX_EMAIL_LOCAL_LENGTH = 64

_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

DEFAULT_PUBLIC_EMAIL_DATASET_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "public_email_domains.json"
)


class PublicEmailDatasetError(Exception):
    """Raised when the public email-provider dataset fails integrity or syntax validation."""


@dataclass(frozen=True)
class RecruiterVerificationResult:
    """Structured result returned by the offline recruiter email verification service."""

    email_syntax: str
    email_domain: str | None
    provider_classification: str
    domain_relationship: str
    verification_findings: list[dict[str, Any]] = field(default_factory=list)
    unverified_checks: list[dict[str, Any]] = field(default_factory=list)
    explanations: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert result into a serializable dictionary."""
        return {
            "email_syntax": self.email_syntax,
            "email_domain": self.email_domain,
            "provider_classification": self.provider_classification,
            "domain_relationship": self.domain_relationship,
            "verification_findings": self.verification_findings,
            "unverified_checks": self.unverified_checks,
            "explanations": self.explanations,
        }


def load_public_email_dataset(dataset_path: str | Path | None = None) -> dict[str, Any]:
    """Load and strictly validate the public email-provider reference dataset.

    Raises:
        PublicEmailDatasetError: If file is missing, JSON is invalid, or schema/integrity fails.
    """
    resolved_path = Path(dataset_path or DEFAULT_PUBLIC_EMAIL_DATASET_PATH).resolve()

    if not resolved_path.is_file():
        raise PublicEmailDatasetError(
            f"Public email-provider dataset file not found at: {resolved_path}"
        )

    try:
        with open(resolved_path, "r", encoding="utf-8") as f:
            raw_data = json.load(f)
    except json.JSONDecodeError as err:
        raise PublicEmailDatasetError(
            f"Invalid JSON syntax in public email dataset '{resolved_path}': {err}"
        ) from err
    except Exception as err:
        raise PublicEmailDatasetError(
            f"Failed to read public email dataset '{resolved_path}': {err}"
        ) from err

    if not isinstance(raw_data, dict):
        raise PublicEmailDatasetError(
            "Public email dataset top-level structure must be a JSON object."
        )

    required_top_keys = {
        "schema_version",
        "dataset_name",
        "last_updated_on",
        "coverage_note",
        "providers",
    }
    missing_top = required_top_keys - set(raw_data.keys())
    if missing_top:
        raise PublicEmailDatasetError(
            f"Public email dataset missing required top-level keys: {sorted(missing_top)}"
        )

    for text_key in ("schema_version", "dataset_name", "coverage_note"):
        if not isinstance(raw_data[text_key], str) or not raw_data[text_key].strip():
            raise PublicEmailDatasetError(
                f"Public email dataset '{text_key}' must be a non-empty string."
            )

    if not isinstance(raw_data["last_updated_on"], str) or not _DATE_RE.match(
        raw_data["last_updated_on"]
    ):
        raise PublicEmailDatasetError(
            "Public email dataset 'last_updated_on' must be a valid ISO date (YYYY-MM-DD)."
        )

    providers = raw_data["providers"]
    if not isinstance(providers, list):
        raise PublicEmailDatasetError("Public email dataset 'providers' must be a list.")

    seen_provider_ids: set[str] = set()
    seen_domains: dict[str, str] = {}

    for idx, provider in enumerate(providers):
        if not isinstance(provider, dict):
            raise PublicEmailDatasetError(f"Provider at index {idx} must be a JSON object.")

        required_provider_keys = {
            "provider_id",
            "provider_name",
            "provider_type",
            "domains",
            "sources",
            "last_reviewed_on",
        }
        missing_prov_keys = required_provider_keys - set(provider.keys())
        if missing_prov_keys:
            raise PublicEmailDatasetError(
                f"Provider at index {idx} missing required fields: {sorted(missing_prov_keys)}"
            )

        provider_id = provider["provider_id"]
        if not isinstance(provider_id, str) or not provider_id.strip():
            raise PublicEmailDatasetError(
                f"Provider at index {idx} has invalid or empty 'provider_id'."
            )
        if provider_id in seen_provider_ids:
            raise PublicEmailDatasetError(
                f"Duplicate 'provider_id' detected: '{provider_id}'."
            )
        seen_provider_ids.add(provider_id)

        for key_name in ("provider_name", "provider_type"):
            if not isinstance(provider[key_name], str) or not provider[key_name].strip():
                raise PublicEmailDatasetError(
                    f"Provider '{provider_id}' has invalid or empty '{key_name}'."
                )

        if not isinstance(provider["last_reviewed_on"], str) or not _DATE_RE.match(
            provider["last_reviewed_on"]
        ):
            raise PublicEmailDatasetError(
                f"Provider '{provider_id}' has invalid 'last_reviewed_on' date format."
            )

        # Sources validation
        sources = provider["sources"]
        if not isinstance(sources, list) or len(sources) == 0:
            raise PublicEmailDatasetError(
                f"Provider '{provider_id}' must contain a non-empty 'sources' list."
            )

        sources_by_id: dict[str, dict[str, Any]] = {}
        for s_idx, source in enumerate(sources):
            if not isinstance(source, dict):
                raise PublicEmailDatasetError(
                    f"Source {s_idx} in provider '{provider_id}' must be an object."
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
            missing_src_keys = required_source_keys - set(source.keys())
            if missing_src_keys:
                raise PublicEmailDatasetError(
                    f"Source {s_idx} in provider '{provider_id}' missing keys: {sorted(missing_src_keys)}"
                )

            source_id = source["source_id"]
            if not isinstance(source_id, str) or not source_id.strip():
                raise PublicEmailDatasetError(
                    f"Invalid 'source_id' in provider '{provider_id}'."
                )
            if source_id in sources_by_id:
                raise PublicEmailDatasetError(
                    f"Duplicate 'source_id' '{source_id}' within provider '{provider_id}'."
                )

            for field_name in ("publisher", "title", "source_type"):
                if not isinstance(source[field_name], str) or not source[field_name].strip():
                    raise PublicEmailDatasetError(
                        f"Empty source {field_name} in provider '{provider_id}'."
                    )

            url = source["url"]
            if not isinstance(url, str) or not url.startswith("https://"):
                raise PublicEmailDatasetError(
                    f"Source URL '{url}' in provider '{provider_id}' must be a secure HTTPS URL."
                )

            if not isinstance(source["retrieved_on"], str) or not _DATE_RE.match(
                source["retrieved_on"]
            ):
                raise PublicEmailDatasetError(
                    f"Source '{source_id}' in provider '{provider_id}' has invalid 'retrieved_on' date."
                )

            supports_fields = source["supports_fields"]
            if not isinstance(supports_fields, list) or len(supports_fields) == 0:
                raise PublicEmailDatasetError(
                    f"Source '{source_id}' in provider '{provider_id}' must have non-empty 'supports_fields'."
                )
            if not all(isinstance(sf, str) and sf.strip() for sf in supports_fields):
                raise PublicEmailDatasetError(
                    f"Source '{source_id}' in provider '{provider_id}' has invalid entries in 'supports_fields'."
                )

            sources_by_id[source_id] = source

        # Domains validation
        domains = provider["domains"]
        if not isinstance(domains, list) or len(domains) == 0:
            raise PublicEmailDatasetError(
                f"Provider '{provider_id}' must contain a non-empty 'domains' list."
            )

        for d_idx, domain_entry in enumerate(domains):
            if not isinstance(domain_entry, dict):
                raise PublicEmailDatasetError(
                    f"Domain entry {d_idx} in provider '{provider_id}' must be an object."
                )

            raw_dom = domain_entry.get("domain")
            if not isinstance(raw_dom, str) or not raw_dom.strip():
                raise PublicEmailDatasetError(
                    f"Domain entry {d_idx} in provider '{provider_id}' has invalid or empty 'domain'."
                )
            if raw_dom != raw_dom.strip().lower() or not _is_valid_hostname(raw_dom):
                raise PublicEmailDatasetError(
                    f"Domain '{raw_dom}' in provider '{provider_id}' must be a valid lowercase hostname."
                )

            if raw_dom in seen_domains:
                conflicting_pid = seen_domains[raw_dom]
                raise PublicEmailDatasetError(
                    f"Duplicate provider domain '{raw_dom}' in provider '{provider_id}' "
                    f"(already registered under '{conflicting_pid}')."
                )
            seen_domains[raw_dom] = provider_id

            source_ids = domain_entry.get("source_ids")
            if not isinstance(source_ids, list) or len(source_ids) == 0:
                raise PublicEmailDatasetError(
                    f"Domain '{raw_dom}' in provider '{provider_id}' must have a non-empty 'source_ids' list."
                )
            for sid in source_ids:
                if not isinstance(sid, str) or not sid.strip():
                    raise PublicEmailDatasetError(
                        f"Domain '{raw_dom}' in provider '{provider_id}' contains an empty source ID."
                    )
                if sid not in sources_by_id:
                    raise PublicEmailDatasetError(
                        f"Domain '{raw_dom}' in provider '{provider_id}' references non-existent source_id '{sid}'."
                    )
                if "domains" not in sources_by_id[sid]["supports_fields"]:
                    raise PublicEmailDatasetError(
                        f"Domain '{raw_dom}' in provider '{provider_id}' references source_id '{sid}' "
                        "which does not declare 'domains' in supports_fields."
                    )

    return raw_data


def extract_and_validate_email_domain(raw_email: str) -> str | None:
    """Validate email syntax consistently with Stage 2 rules and return lowercase domain.

    Returns None if the email exceeds length bounds or fails Stage 2 syntax rules.
    Performs zero network, DNS, or MX operations.
    """
    cleaned = raw_email.strip()
    if not cleaned or len(cleaned) > MAX_EMAIL_LENGTH:
        return None
    if any(ch.isspace() for ch in cleaned) or cleaned.count("@") != 1:
        return None

    local_part, domain_part = cleaned.split("@")
    if not (1 <= len(local_part) <= MAX_EMAIL_LOCAL_LENGTH):
        return None
    if local_part.startswith(".") or local_part.endswith(".") or ".." in local_part:
        return None
    if not _EMAIL_LOCAL_RE.match(local_part):
        return None

    normalized_domain = domain_part.lower()
    if not _is_valid_hostname(normalized_domain):
        return None

    return normalized_domain


def are_domains_structurally_related(domain_a: str, domain_b: str) -> bool:
    """Return True when two normalized hostnames are equal or share an exact DNS-label parent."""
    norm_a = domain_a.strip().lower()
    norm_b = domain_b.strip().lower()
    if not norm_a or not norm_b:
        return False
    return (
        norm_a == norm_b
        or norm_a.endswith(f".{norm_b}")
        or norm_b.endswith(f".{norm_a}")
    )


class RecruiterVerifier:
    """Offline recruiter email syntax, public-webmail classification, and domain comparison."""

    def __init__(self, dataset_path: str | Path | None = None) -> None:
        self.dataset_path = dataset_path or DEFAULT_PUBLIC_EMAIL_DATASET_PATH
        self._dataset: dict[str, Any] | None = None
        self._domain_index: dict[str, dict[str, Any]] = {}
        self._load_error: str | None = None
        self._risk_engine = RiskEngine()
        self._load_and_index()

    def _load_and_index(self) -> None:
        """Load and index exact provider domains. Store error safely on failure."""
        try:
            self._dataset = load_public_email_dataset(self.dataset_path)
            for provider in self._dataset["providers"]:
                for dom_entry in provider["domains"]:
                    self._domain_index[dom_entry["domain"]] = provider
            self._load_error = None
        except Exception as err:
            self._dataset = None
            self._domain_index = {}
            self._load_error = str(err)

    @property
    def is_loaded(self) -> bool:
        """Return True if the public-email dataset loaded and validated cleanly."""
        return self._dataset is not None and self._load_error is None

    def _build_canonical_finding(
        self,
        code: str,
        supporting_evidence: str,
        explanation: str,
    ) -> dict[str, Any]:
        """Build a canonical WarningIndicator validated via the RiskEngine interface."""
        candidate = create_warning_indicator(
            code=code,
            supporting_evidence=supporting_evidence,
            explanation=explanation,
        )
        validated = self._risk_engine.validate_verification_finding(candidate)
        if validated is None:
            raise ValueError(f"Generated verification finding failed canonical validation: {code}")
        return validated.to_dict()

    def verify(
        self,
        recruiter_email: Any = None,
        company_website: Any = None,
        domain_result: DomainVerificationResult | None = None,
    ) -> RecruiterVerificationResult:
        """Analyze recruiter email, classify public webmail, and compare domains safely."""
        if domain_result is None:
            domain_result = verify_domain(company_website)

        unverified_checks: list[dict[str, Any]] = []
        verification_findings: list[dict[str, Any]] = []
        explanations: dict[str, str] = {}

        # Always disclose offline employment/authority non-verifiability
        unverified_checks.append({
            "check": "recruiter_employment_status",
            "status": "UNAVAILABLE",
            "reason": (
                "Recruiter active employment standing, authorization to represent the company, "
                "and offer authenticity cannot be verified by an offline screening tool."
            ),
        })

        # 1. Missing or invalid recruiter email handling
        if recruiter_email is None or (isinstance(recruiter_email, str) and not recruiter_email.strip()):
            unverified_checks.append({
                "check": "recruiter_email",
                "status": "NOT_PROVIDED",
                "reason": (
                    "Recruiter email was not provided; public-webmail classification and "
                    "domain comparison could not be performed."
                ),
            })
            if domain_result.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED:
                unverified_checks.append({
                    "check": "company_website",
                    "status": "NOT_PROVIDED",
                    "reason": "Company website was not provided.",
                })
            elif domain_result.domain_syntax == DOMAIN_SYNTAX_INVALID:
                unverified_checks.append({
                    "check": "company_website",
                    "status": "UNABLE_TO_ASSESS",
                    "reason": "Company website syntax is invalid; domain could not be extracted.",
                })
            explanations["email_syntax"] = "No recruiter email address was provided."
            explanations["provider_classification"] = (
                "Provider classification was not performed because no recruiter email was provided."
            )
            explanations["domain_comparison"] = (
                "Domain comparison could not be performed because no recruiter email was provided."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_NOT_PROVIDED,
                email_domain=None,
                provider_classification=PUBLIC_WEBMAIL_NOT_PROVIDED,
                domain_relationship=DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        if not isinstance(recruiter_email, str):
            unverified_checks.append({
                "check": "recruiter_email",
                "status": "UNABLE_TO_ASSESS",
                "reason": "Recruiter email was not a valid string.",
            })
            explanations["email_syntax"] = "Recruiter email must be a string."
            explanations["provider_classification"] = (
                "Unable to classify email provider due to invalid recruiter email type."
            )
            explanations["domain_comparison"] = (
                "Domain comparison could not be performed due to invalid recruiter email type."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_INVALID,
                email_domain=None,
                provider_classification=PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE,
                domain_relationship=DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        cleaned_email = recruiter_email.strip()
        email_domain = extract_and_validate_email_domain(cleaned_email)
        if email_domain is None:
            unverified_checks.append({
                "check": "recruiter_email",
                "status": "UNABLE_TO_ASSESS",
                "reason": (
                    "Recruiter email syntax is invalid; email domain could not be extracted "
                    "for classification or comparison."
                ),
            })
            explanations["email_syntax"] = "Submitted recruiter email syntax is invalid."
            explanations["provider_classification"] = (
                "Unable to classify email provider because the recruiter email syntax is invalid."
            )
            explanations["domain_comparison"] = (
                "Domain comparison could not be performed because the recruiter email syntax is invalid."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_INVALID,
                email_domain=None,
                provider_classification=PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE,
                domain_relationship=DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        explanations["email_syntax"] = (
            f"Recruiter email conforms to valid syntax with normalized domain '{email_domain}'."
        )

        # 2. Check dataset availability before classifying provider
        if not self.is_loaded:
            unverified_checks.append({
                "check": "public_webmail_classification",
                "status": "UNAVAILABLE",
                "reason": (
                    "Public email-provider reference dataset is unavailable or failed integrity "
                    f"validation ({self._load_error}); email cannot be classified safely."
                ),
            })
            explanations["provider_classification"] = (
                "Unable to determine whether the email domain belongs to a public webmail provider "
                "because the local reference dataset failed to load."
            )
            explanations["domain_comparison"] = (
                "Domain mismatch evaluation was skipped because public-webmail classification could "
                "not be completed reliably."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain=email_domain,
                provider_classification=PUBLIC_WEBMAIL_UNABLE_TO_DETERMINE,
                domain_relationship=DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        # 3. Exact public-webmail provider lookup (no subdomain suffix matching)
        matched_provider = self._domain_index.get(email_domain)
        if matched_provider is not None:
            provider_name = matched_provider["provider_name"]
            webmail_explanation = (
                f"Email domain '{email_domain}' matched '{provider_name}' in the local curated "
                "public-webmail reference dataset. This classification verifies only that the email "
                "domain belongs to a documented public webmail provider; it does NOT verify recruiter "
                "identity, active employment, authorization to represent the company, or internship "
                "authenticity."
            )
            explanations["provider_classification"] = webmail_explanation

            finding = self._build_canonical_finding(
                code=INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
                supporting_evidence=cleaned_email,
                explanation=webmail_explanation,
            )
            verification_findings.append(finding)

            # Precedence rule: public webmail suppresses DOMAIN_MISMATCH
            if domain_result.domain_syntax == DOMAIN_SYNTAX_VALID and domain_result.hostname:
                relationship = DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL
                explanations["domain_comparison"] = (
                    f"Recruiter email uses documented public webmail domain '{email_domain}' "
                    f"(compared alongside website hostname '{domain_result.hostname}'). "
                    "DOMAIN_MISMATCH comparison was suppressed by the public-webmail precedence rule "
                    "so a single public-webmail observation is not double-penalized."
                )
            else:
                relationship = DOMAIN_RELATIONSHIP_NOT_COMPARABLE
                if domain_result.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED:
                    unverified_checks.append({
                        "check": "company_website",
                        "status": "NOT_PROVIDED",
                        "reason": (
                            "Company website was not provided; website comparison is not applicable."
                        ),
                    })
                else:
                    unverified_checks.append({
                        "check": "company_website",
                        "status": "UNABLE_TO_ASSESS",
                        "reason": "Company website syntax is invalid; domain could not be extracted.",
                    })
                explanations["domain_comparison"] = (
                    "Public webmail classification succeeded; company website was unavailable or "
                    "invalid, and DOMAIN_MISMATCH remains suppressed under public-webmail precedence."
                )

            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain=email_domain,
                provider_classification=PUBLIC_WEBMAIL_LISTED,
                domain_relationship=relationship,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        # 4. Domain not listed in the public-webmail reference dataset
        explanations["provider_classification"] = (
            f"Domain '{email_domain}' is not listed in the local public-webmail reference dataset. "
            "Note: Absence from this small reference list does not prove that the domain is a "
            "corporate email domain or operated by the hiring organization."
        )

        # Evaluate website domain availability before comparing
        if domain_result.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED:
            unverified_checks.append({
                "check": "company_website",
                "status": "NOT_PROVIDED",
                "reason": (
                    "Company website was not provided; recruiter and company domain comparison "
                    "could not be performed."
                ),
            })
            explanations["domain_comparison"] = (
                "Company website was not provided, so structural domain comparison could not be performed."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain=email_domain,
                provider_classification=PUBLIC_WEBMAIL_NOT_LISTED,
                domain_relationship=DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        if domain_result.domain_syntax != DOMAIN_SYNTAX_VALID or not domain_result.hostname:
            unverified_checks.append({
                "check": "company_website",
                "status": "UNABLE_TO_ASSESS",
                "reason": (
                    "Company website syntax is invalid; recruiter and company domain comparison "
                    "could not be performed."
                ),
            })
            explanations["domain_comparison"] = (
                "Submitted company website could not yield a valid hostname, so structural domain "
                "comparison could not be performed."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain=email_domain,
                provider_classification=PUBLIC_WEBMAIL_NOT_LISTED,
                domain_relationship=DOMAIN_RELATIONSHIP_NOT_COMPARABLE,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        website_hostname = domain_result.hostname
        if are_domains_structurally_related(email_domain, website_hostname):
            explanations["domain_comparison"] = (
                f"Submitted recruiter email domain '{email_domain}' aligns structurally with "
                f"submitted website hostname '{website_hostname}' (equal or exact DNS-label parent "
                "relationship). Note: Structural domain alignment does not establish domain "
                "ownership, email authenticity, or recruiter authorization."
            )
            return RecruiterVerificationResult(
                email_syntax=EMAIL_SYNTAX_VALID,
                email_domain=email_domain,
                provider_classification=PUBLIC_WEBMAIL_NOT_LISTED,
                domain_relationship=DOMAIN_RELATIONSHIP_RELATED,
                verification_findings=verification_findings,
                unverified_checks=unverified_checks,
                explanations=explanations,
            )

        # 5. Potential domain mismatch -> emit canonical DOMAIN_MISMATCH (+20)
        mismatch_explanation = (
            f"The submitted recruiter email domain '{email_domain}' differs structurally from the "
            f"submitted company website hostname '{website_hostname}'. The domain '{email_domain}' "
            "is not recognized in the current public-webmail reference dataset (absence from this "
            "list does not prove it is a corporate email domain). This finding represents a "
            "structural difference between submitted domains, not confirmed impersonation; an "
            "external recruitment agency or legitimate partner could explain the difference. "
            "Recruiter identity and authority remain unverified."
        )
        explanations["domain_comparison"] = mismatch_explanation

        mismatch_finding = self._build_canonical_finding(
            code=INDICATOR_DOMAIN_MISMATCH,
            supporting_evidence=(
                f"Recruiter email domain '{email_domain}' differs from submitted company website "
                f"hostname '{website_hostname}'"
            ),
            explanation=mismatch_explanation,
        )
        verification_findings.append(mismatch_finding)

        return RecruiterVerificationResult(
            email_syntax=EMAIL_SYNTAX_VALID,
            email_domain=email_domain,
            provider_classification=PUBLIC_WEBMAIL_NOT_LISTED,
            domain_relationship=DOMAIN_RELATIONSHIP_MISMATCH,
            verification_findings=verification_findings,
            unverified_checks=unverified_checks,
            explanations=explanations,
        )


def verify_recruiter_email(
    recruiter_email: Any = None,
    company_website: Any = None,
    domain_result: DomainVerificationResult | None = None,
    dataset_path: str | Path | None = None,
) -> RecruiterVerificationResult:
    """Functional convenience entry point for offline recruiter email verification."""
    verifier = RecruiterVerifier(dataset_path=dataset_path)
    return verifier.verify(
        recruiter_email=recruiter_email,
        company_website=company_website,
        domain_result=domain_result,
    )
