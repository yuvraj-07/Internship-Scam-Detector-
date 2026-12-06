"""Unified verification aggregation service integrating Stage 4.1–4.3 verifiers with RiskEngine."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
import uuid

from app.engine.indicators import (
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_FEE_SUSPECTED_TEXT,
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    INDICATOR_SENSITIVE_CREDENTIALS,
    INDICATOR_SENSITIVE_INFO_TEXT,
    SEVERITY_CRITICAL,
    WarningIndicator,
)
from app.engine.risk_engine import RiskAssessmentResult, RiskEngine
from app.verifiers.company_verifier import (
    COMPANY_MATCH_LISTED,
    COMPANY_MATCH_NOT_FOUND,
    COMPANY_MATCH_UNABLE_TO_DETERMINE,
    VALID_COMPANY_MATCH_STATUSES,
    CompanyMatchResult,
    CompanyVerifier,
)
from app.verifiers.domain_verifier import (
    DOMAIN_SYNTAX_INVALID,
    DOMAIN_SYNTAX_NOT_PROVIDED,
    DOMAIN_SYNTAX_VALID,
    VALID_DOMAIN_SYNTAX_STATUSES,
    WEBSITE_AUTHENTICITY_NOT_VERIFIED,
    DomainVerificationResult,
    DomainVerifier,
)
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
    RecruiterVerificationResult,
    RecruiterVerifier,
)

COMPANY_PILLAR_SOURCE_LABEL = (
    "Curated offline Indian company reference dataset (known_companies.json)"
)

_STATUS_PRIORITY = {
    "UNAVAILABLE": 3,
    "UNABLE_TO_ASSESS": 2,
    "INCONCLUSIVE": 2,
    "NOT_PROVIDED": 1,
}

_BEHAVIORAL_CRITICAL_CODES = frozenset({
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_SENSITIVE_CREDENTIALS,
})

_DOMAIN_COMPARISON_LABELS = {
    DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL: "Public webmail provider",
    DOMAIN_RELATIONSHIP_RELATED: "Corporate domain alignment observed",
    DOMAIN_RELATIONSHIP_MISMATCH: "Domain mismatch observed",
    DOMAIN_RELATIONSHIP_NOT_COMPARABLE: "Unable to assess",
    DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE: "Unable to assess",
}


@dataclass(frozen=True)
class UnifiedAssessmentResult:
    """Serializable unified assessment result conforming to Phase 3 API response contract."""

    assessment_id: str
    timestamp: str
    risk_score: int
    risk_category: str
    risk_label: str
    summary: str
    impersonation_notice: str | None
    score_disclaimer: str
    verification_pillars: dict[str, Any]
    warning_indicators: list[dict[str, Any]]
    unverified_checks: list[dict[str, Any]]
    suppressed_indicators: list[dict[str, Any]]
    recommendations: list[str]

    def to_dict(self) -> dict[str, Any]:
        """Convert the unified assessment result into a JSON-serializable dictionary."""
        return {
            "assessment_id": self.assessment_id,
            "timestamp": self.timestamp,
            "risk_score": self.risk_score,
            "risk_category": self.risk_category,
            "risk_label": self.risk_label,
            "summary": self.summary,
            "impersonation_notice": self.impersonation_notice,
            "score_disclaimer": self.score_disclaimer,
            "verification_pillars": self.verification_pillars,
            "warning_indicators": self.warning_indicators,
            "unverified_checks": self.unverified_checks,
            "suppressed_indicators": self.suppressed_indicators,
            "recommendations": self.recommendations,
        }


class VerificationService:
    """Orchestrates company, domain, and recruiter verifiers with the deterministic RiskEngine."""

    def __init__(
        self,
        company_verifier: CompanyVerifier | None = None,
        domain_verifier: DomainVerifier | None = None,
        recruiter_verifier: RecruiterVerifier | None = None,
        risk_engine: RiskEngine | None = None,
    ) -> None:
        self._company_verifier = company_verifier or CompanyVerifier()
        self._domain_verifier = domain_verifier or DomainVerifier()
        self._recruiter_verifier = recruiter_verifier or RecruiterVerifier()
        self._risk_engine = risk_engine or RiskEngine()

    def _run_company_verification(
        self, company_name: Any
    ) -> tuple[dict[str, Any], list[dict[str, Any]], CompanyMatchResult | None]:
        """Invoke CompanyVerifier safely, handling unavailable/invalid results explicitly."""
        raw_result = self._company_verifier.verify(company_name)
        extra_checks: list[dict[str, Any]] = []

        if (
            not isinstance(raw_result, CompanyMatchResult)
            or raw_result.status not in VALID_COMPANY_MATCH_STATUSES
        ):
            pillar = {
                "status": COMPANY_MATCH_UNABLE_TO_DETERMINE,
                "source": COMPANY_PILLAR_SOURCE_LABEL,
                "matched_company_id": None,
                "match_type": None,
                "matched_name": None,
                "official_domains": [],
                "sources": [],
                "details": (
                    "Unable to determine company presence in the local reference dataset: "
                    "Company verification service returned an invalid reference result."
                ),
            }
            extra_checks.append({
                "check": "company_reference_lookup",
                "status": "UNAVAILABLE",
                "reason": "Company reference verification returned an invalid or unavailable result.",
            })
            return pillar, extra_checks, None

        official_domains: list[dict[str, Any]] = []
        if isinstance(raw_result.company_record, dict):
            raw_domains = raw_result.company_record.get("official_domains", [])
            if isinstance(raw_domains, list):
                official_domains = list(raw_domains)

        if raw_result.status == COMPANY_MATCH_UNABLE_TO_DETERMINE:
            verifier_loaded = getattr(self._company_verifier, "is_loaded", True)
            if not verifier_loaded or "unavailable" in raw_result.explanation.lower():
                extra_checks.append({
                    "check": "company_reference_lookup",
                    "status": "UNAVAILABLE",
                    "reason": raw_result.explanation,
                })
            else:
                extra_checks.append({
                    "check": "company_reference_lookup",
                    "status": "NOT_PROVIDED",
                    "reason": raw_result.explanation,
                })

        pillar = {
            "status": raw_result.status,
            "source": COMPANY_PILLAR_SOURCE_LABEL,
            "matched_company_id": raw_result.matched_company_id,
            "match_type": raw_result.match_type,
            "matched_name": raw_result.matched_name,
            "official_domains": official_domains,
            "sources": list(raw_result.sources) if isinstance(raw_result.sources, list) else [],
            "details": raw_result.explanation,
        }
        return pillar, extra_checks, raw_result

    def _run_domain_verification(
        self, company_website: Any
    ) -> tuple[DomainVerificationResult, str, list[dict[str, Any]]]:
        """Invoke DomainVerifier once and normalize any unavailable domain check result."""
        raw_domain = self._domain_verifier.verify(company_website)
        extra_checks: list[dict[str, Any]] = []

        if (
            not isinstance(raw_domain, DomainVerificationResult)
            or raw_domain.domain_syntax not in VALID_DOMAIN_SYNTAX_STATUSES
        ):
            fallback_result = DomainVerificationResult(
                domain_syntax=DOMAIN_SYNTAX_INVALID,
                hostname=None,
                website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
                explanation=(
                    "Website domain check is unavailable. Website ownership, availability, "
                    "and authenticity have not been verified."
                ),
            )
            extra_checks.append({
                "check": "company_website",
                "status": "UNAVAILABLE",
                "reason": "Website domain verification service returned an unavailable or invalid result.",
            })
            return fallback_result, "UNAVAILABLE", extra_checks

        # Enforce permanent NOT_VERIFIED authenticity invariant
        safe_result = DomainVerificationResult(
            domain_syntax=raw_domain.domain_syntax,
            hostname=raw_domain.hostname,
            website_authenticity=WEBSITE_AUTHENTICITY_NOT_VERIFIED,
            explanation=raw_domain.explanation,
        )
        if safe_result.domain_syntax == DOMAIN_SYNTAX_NOT_PROVIDED:
            extra_checks.append({
                "check": "company_website",
                "status": "NOT_PROVIDED",
                "reason": (
                    "Company website was not provided; website syntax and domain comparison "
                    "could not be performed."
                ),
            })
        elif safe_result.domain_syntax == DOMAIN_SYNTAX_INVALID:
            extra_checks.append({
                "check": "company_website",
                "status": "UNABLE_TO_ASSESS",
                "reason": (
                    "Company website syntax is invalid; domain could not be extracted for verification."
                ),
            })

        return safe_result, safe_result.domain_syntax, extra_checks

    def _collect_canonical_findings(
        self, raw_findings: Any
    ) -> list[WarningIndicator]:
        """Validate and deduplicate canonical verification findings without score rewriting."""
        if not isinstance(raw_findings, list):
            return []

        collected: list[WarningIndicator] = []
        seen_codes: set[str] = set()

        for candidate in raw_findings:
            validated = self._risk_engine.validate_verification_finding(candidate)
            if validated is None:
                continue
            if validated.code in seen_codes:
                continue
            seen_codes.add(validated.code)
            collected.append(validated)

        # Enforce public-webmail precedence if both ever appeared simultaneously
        if (
            INDICATOR_RECRUITER_PUBLIC_WEBMAIL in seen_codes
            and INDICATOR_DOMAIN_MISMATCH in seen_codes
        ):
            collected = [ind for ind in collected if ind.code != INDICATOR_DOMAIN_MISMATCH]

        return collected

    def _aggregate_unverified_checks(
        self,
        *check_lists: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Combine and deduplicate unverified checks across components preserving reasons."""
        merged_by_name: dict[str, dict[str, Any]] = {}
        ordered_names: list[str] = []

        for check_list in check_lists:
            if not isinstance(check_list, list):
                continue
            for entry in check_list:
                if not isinstance(entry, dict):
                    continue
                check_name = entry.get("check")
                status = entry.get("status")
                reason = entry.get("reason")
                if (
                    not isinstance(check_name, str)
                    or not check_name.strip()
                    or not isinstance(status, str)
                    or not isinstance(reason, str)
                ):
                    continue

                if check_name not in merged_by_name:
                    merged_by_name[check_name] = {
                        "check": check_name,
                        "status": status,
                        "reason": reason,
                    }
                    ordered_names.append(check_name)
                else:
                    existing = merged_by_name[check_name]
                    if _STATUS_PRIORITY.get(status, 0) > _STATUS_PRIORITY.get(
                        existing["status"], 0
                    ):
                        merged_by_name[check_name] = {
                            "check": check_name,
                            "status": status,
                            "reason": reason,
                        }

        return [merged_by_name[name] for name in ordered_names]

    def _build_recruiter_pillar(
        self,
        recruiter_result: RecruiterVerificationResult,
        domain_syntax_status: str,
    ) -> dict[str, Any]:
        """Build structured recruiter_identity pillar preserving verified limits."""
        if domain_syntax_status == "UNAVAILABLE":
            relationship = DOMAIN_RELATIONSHIP_NOT_COMPARABLE
            domain_comparison = "Unable to assess"
        else:
            relationship = recruiter_result.domain_relationship
            if (
                recruiter_result.provider_classification == PUBLIC_WEBMAIL_LISTED
                and domain_syntax_status != DOMAIN_SYNTAX_VALID
            ):
                domain_comparison = "Public webmail provider"
            else:
                domain_comparison = _DOMAIN_COMPARISON_LABELS.get(
                    relationship, "Unable to assess"
                )

        explanations = (
            dict(recruiter_result.explanations)
            if isinstance(recruiter_result.explanations, dict)
            else {}
        )
        detail_parts = [
            explanations.get("provider_classification", ""),
            explanations.get("domain_comparison", ""),
            "Note: Offline screening cannot verify recruiter identity, employment, or authorization.",
        ]
        details = " ".join(part.strip() for part in detail_parts if part and part.strip())

        return {
            "email_syntax": recruiter_result.email_syntax,
            "email_domain": recruiter_result.email_domain,
            "provider_classification": recruiter_result.provider_classification,
            "domain_relationship": relationship,
            "domain_comparison": domain_comparison,
            "explanations": explanations,
            "details": details,
        }

    def _build_offer_credibility_pillar(
        self,
        engine_result: RiskAssessmentResult,
    ) -> dict[str, Any]:
        """Build offer_credibility pillar summarizing behavioral offer and questionnaire signals."""
        behavioral_warnings = [
            w
            for w in engine_result.warning_indicators
            if w["code"] not in (INDICATOR_DOMAIN_MISMATCH, INDICATOR_RECRUITER_PUBLIC_WEBMAIL)
        ]

        if any(w["code"] in _BEHAVIORAL_CRITICAL_CODES or w["severity"] == SEVERITY_CRITICAL for w in behavioral_warnings):
            status = "Critical Red Flag"
            names = ", ".join(w["name"] for w in behavioral_warnings)
            details = (
                f"Critical behavioral warning indicators identified ({names}). "
                "Conditioning selection on candidate fees or soliciting security credentials "
                "represents a severe recruitment risk."
            )
        elif behavioral_warnings:
            status = "Potential Concern"
            names = ", ".join(w["name"] for w in behavioral_warnings)
            details = (
                f"Behavioral warning indicators detected in offer details ({names}). "
                "Independent verification is recommended before proceeding."
            )
        else:
            status = "No Red Flags Detected"
            details = (
                "No behavioral red flags were detected in the offer text or questionnaire responses. "
                "Note: Absence of detected red flags does not guarantee offer authenticity."
            )

        return {
            "status": status,
            "details": details,
        }

    def _build_impersonation_notice(
        self,
        cleaned_data: dict[str, Any],
        company_pillar: dict[str, Any],
        recruiter_pillar: dict[str, Any],
        risk_score: int,
    ) -> str | None:
        """Emit impersonation notice when a listed company coincides with recruiter or score risk."""
        if company_pillar["status"] != COMPANY_MATCH_LISTED:
            return None

        has_recruiter_signal = (
            recruiter_pillar["provider_classification"] == PUBLIC_WEBMAIL_LISTED
            or recruiter_pillar["domain_relationship"] == DOMAIN_RELATIONSHIP_MISMATCH
        )
        if not has_recruiter_signal and risk_score < 26:
            return None

        display_name = company_pillar.get("matched_name") or str(
            cleaned_data.get("company_name", "")
        ).strip()

        if recruiter_pillar["provider_classification"] == PUBLIC_WEBMAIL_LISTED:
            email_domain = recruiter_pillar.get("email_domain") or "public webmail"
            context_sentence = (
                f"However, the recruiter used a free public webmail service ({email_domain})."
            )
        elif recruiter_pillar["domain_relationship"] == DOMAIN_RELATIONSHIP_MISMATCH:
            email_domain = recruiter_pillar.get("email_domain") or "an external domain"
            context_sentence = (
                f"However, the recruiter's email domain ({email_domain}) differs from the "
                "submitted company website hostname."
            )
        else:
            context_sentence = (
                "However, significant warning indicators were identified in the submitted offer."
            )

        return (
            f"A company named '{display_name}' matches a documented entry in the local Indian "
            f"company reference dataset. {context_sentence} A name match in a local reference "
            "dataset does NOT establish legal legitimacy, domain ownership, current operations, "
            "recruiter authorization, or internship authenticity."
        )

    def _build_recommendations(
        self,
        risk_score: int,
        warning_indicators: list[dict[str, Any]],
    ) -> list[str]:
        """Generate actionable, measured recommendations aligned with API specification."""
        has_critical = any(
            ind["code"] in _BEHAVIORAL_CRITICAL_CODES or ind["severity"] == SEVERITY_CRITICAL
            for ind in warning_indicators
        )
        if risk_score >= 61 or has_critical:
            return [
                "Do NOT transfer any money or provide account credentials under any circumstance.",
                "Independently locate the official company website and contact their verified HR department directly.",
                "Verify the recruiter's employment and authorization through official corporate channels.",
                "Consult your college placement cell or faculty mentor before responding or signing documents.",
            ]

        if risk_score >= 26 or warning_indicators:
            return [
                "Independently locate the official company website and confirm the offer through official HR or careers channels.",
                "Verify the recruiter's identity and authorization to represent the stated organization.",
                "Do NOT pay upfront fees or share account passwords, OTPs, or banking PINs.",
                "Discuss the offer with your college placement cell or faculty mentor before proceeding.",
            ]

        return [
            "Continue with standard due diligence and verify the recruiter via official corporate channels.",
            "Do NOT transfer upfront fees or disclose account passwords, OTPs, or banking credentials.",
            "Consult your college placement cell or faculty mentor if any offer terms remain unclear.",
        ]

    def assess(self, cleaned_data: dict[str, Any]) -> UnifiedAssessmentResult:
        """Run end-to-end verification aggregation and risk assessment on a cleaned payload."""
        if not isinstance(cleaned_data, dict):
            raise TypeError("cleaned_data must be a validated assessment dictionary.")

        # 1. Company reference verification
        company_pillar, company_unverified, _ = self._run_company_verification(
            cleaned_data.get("company_name")
        )

        # 2. Website domain verification (invoked exactly once per assessment)
        domain_result, domain_syntax_status, domain_unverified = self._run_domain_verification(
            cleaned_data.get("company_website")
        )

        # 3. Recruiter email verification (reusing precomputed Stage 4.2 DomainVerificationResult)
        recruiter_result = self._recruiter_verifier.verify(
            recruiter_email=cleaned_data.get("recruiter_email"),
            domain_result=domain_result,
        )

        # 4. Canonical verification finding collection & validation
        canonical_findings = self._collect_canonical_findings(
            recruiter_result.verification_findings
        )

        # 5. Risk engine evaluation (sole authority on score, deduplication, and category)
        engine_result = self._risk_engine.assess(
            cleaned_data,
            verification_findings=canonical_findings,
        )

        # 6. Unified pillar & unverified check aggregation
        website_pillar = {
            "domain_syntax": domain_syntax_status,
            "hostname": domain_result.hostname if domain_syntax_status == DOMAIN_SYNTAX_VALID else None,
            "domain_relationship": (
                DOMAIN_RELATIONSHIP_NOT_COMPARABLE
                if domain_syntax_status == "UNAVAILABLE"
                else recruiter_result.domain_relationship
            ),
            "website_authenticity": WEBSITE_AUTHENTICITY_NOT_VERIFIED,
            "details": domain_result.explanation,
        }

        recruiter_pillar = self._build_recruiter_pillar(
            recruiter_result=recruiter_result,
            domain_syntax_status=domain_syntax_status,
        )

        offer_pillar = self._build_offer_credibility_pillar(engine_result)

        aggregated_unverified = self._aggregate_unverified_checks(
            company_unverified,
            domain_unverified,
            recruiter_result.unverified_checks,
            engine_result.unverified_checks,
        )

        impersonation_notice = self._build_impersonation_notice(
            cleaned_data=cleaned_data,
            company_pillar=company_pillar,
            recruiter_pillar=recruiter_pillar,
            risk_score=engine_result.risk_score,
        )

        recommendations = self._build_recommendations(
            risk_score=engine_result.risk_score,
            warning_indicators=engine_result.warning_indicators,
        )

        return UnifiedAssessmentResult(
            assessment_id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            risk_score=engine_result.risk_score,
            risk_category=engine_result.risk_category,
            risk_label=engine_result.risk_label,
            summary=engine_result.summary,
            impersonation_notice=impersonation_notice,
            score_disclaimer=engine_result.score_disclaimer,
            verification_pillars={
                "company_existence": company_pillar,
                "website_identity": website_pillar,
                "recruiter_identity": recruiter_pillar,
                "offer_credibility": offer_pillar,
            },
            warning_indicators=engine_result.warning_indicators,
            unverified_checks=aggregated_unverified,
            suppressed_indicators=engine_result.suppressed_indicators,
            recommendations=recommendations,
        )


def run_verification_assessment(
    cleaned_data: dict[str, Any],
    service: VerificationService | None = None,
) -> UnifiedAssessmentResult:
    """Convenience entry point to execute the unified Stage 4.4 verification pipeline."""
    active_service = service or VerificationService()
    return active_service.assess(cleaned_data)
