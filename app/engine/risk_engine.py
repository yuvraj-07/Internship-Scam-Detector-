"""Deterministic, explainable risk assessment engine for internship offers."""

from dataclasses import dataclass, field
import re
from typing import Any

from app.engine.indicators import (
    CHECK_AVAILABILITY_AVAILABLE,
    FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT,
    FINDING_STATUS_DETECTED_IN_TEXT,
    FINDING_STATUS_INDEPENDENTLY_VERIFIED,
    FINDING_STATUS_USER_REPORTED,
    INDICATOR_DEFINITIONS,
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_FEE_SUSPECTED_TEXT,
    INDICATOR_FEE_UPFRONT_DEMAND,
    INDICATOR_HIGH_PRESSURE_URGENCY,
    INDICATOR_NO_INTERVIEW_OFFER,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
    INDICATOR_SENSITIVE_CREDENTIALS,
    INDICATOR_SENSITIVE_INFO_TEXT,
    INDICATOR_UNREALISTIC_STIPEND,
    VALID_FINDING_STATUSES,
    WarningIndicator,
    create_warning_indicator,
)

RISK_CATEGORY_LOW = "low"
RISK_CATEGORY_POTENTIAL = "potential"
RISK_CATEGORY_HIGH = "high"

RISK_LABEL_LOW = "Low Concern / Likely Credible"
RISK_LABEL_POTENTIAL = "Potential Concern / Proceed with Caution"
RISK_LABEL_HIGH = "High Risk / Significant Scam Indicators"

MAX_RISK_SCORE = 100
MIN_RISK_SCORE = 0

STANDARD_SCORE_DISCLAIMER = (
    "The risk score is an explainable heuristic screening index based on submitted information "
    "and pattern analysis. A score of 0 means no defined indicators were triggered; it does NOT "
    "guarantee legitimacy or legal authenticity."
)


@dataclass
class RiskAssessmentResult:
    """Complete result produced by the risk assessment engine."""

    risk_score: int
    risk_category: str
    risk_label: str
    warning_indicators: list[dict[str, Any]]
    unverified_checks: list[dict[str, Any]]
    summary: str
    score_disclaimer: str
    suppressed_indicators: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert result into a serializable dictionary."""
        return {
            "risk_score": self.risk_score,
            "risk_category": self.risk_category,
            "risk_label": self.risk_label,
            "warning_indicators": self.warning_indicators,
            "unverified_checks": self.unverified_checks,
            "summary": self.summary,
            "score_disclaimer": self.score_disclaimer,
            "suppressed_indicators": self.suppressed_indicators,
        }


def get_risk_category(score: int) -> tuple[str, str]:
    """Map numeric risk score to approved category identifier and display label."""
    if score <= 25:
        return RISK_CATEGORY_LOW, RISK_LABEL_LOW
    if score <= 60:
        return RISK_CATEGORY_POTENTIAL, RISK_LABEL_POTENTIAL
    return RISK_CATEGORY_HIGH, RISK_LABEL_HIGH


# ---------------------------------------------------------------------------
# Text Pattern Heuristics
# ---------------------------------------------------------------------------

_SENTENCE_SPLIT_RE = re.compile(
    r"(?<!\bRs\.)(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bProf\.)(?<!\betc\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<!\bvs\.)(?<!\b\d\.)(?<=[.!?\n])\s+",
    re.IGNORECASE,
)

# FEE_SUSPECTED_TEXT exclusions: no-fee statements, warnings, optional/independent courses
_FEE_EXCLUSION_RE = re.compile(
    r"(?:"
    r"\b(?:no|zero|without\s+any|neither)\s+(?:registration\s+|training\s+|processing\s+|application\s+|security\s+)?(?:fees?|charges?|deposit|payment|cost)\b|"
    r"\b(?:free\s+of\s+cost|free\s+internship|completely\s+free|100%\s+free)\b|"
    r"\b(?:never|do\s+not|don't)\s+(?:charge|ask|demand|request)\s+(?:any\s+)?(?:fees?|charges?|money|payment|deposit)\b|"
    r"\b(?:beware|warning|caution).*?(?:scam|fraud|money|fees?|pay)\b|"
    r"\b(?:optional|voluntary)\s+(?:certification|course|training|purchase|program(?:me)?|classes)\b|"
    r"\b(?:independent|separate(?:ly)?\s+advertised)\s+(?:paid\s+)?(?:educational|training)\s+(?:programme|program|course|certification)\b|"
    r"\b(?:separate|independent)\s+(?:tuition|course\s+fee|training\s+fee)\b"
    r")",
    re.IGNORECASE,
)

# FEE_SUSPECTED_TEXT positive demand patterns
_FEE_DEMAND_RE = re.compile(
    r"(?:"
    r"\b(?:mandatory|required|compulsory|must\s+pay|need\s+to\s+pay|have\s+to\s+pay|pay|transfer|deposit|send)\s+(?:a\s+)?(?:registration|training|processing|enrollment|security|seat|certificate|internship|onboarding)\s+(?:fee|charges?|deposit|amount)\b|"
    r"\b(?:registration|training|processing|enrollment|security|seat|certificate|onboarding)\s+(?:fee|charges?|deposit)\s+(?:of\s+)?(?:rs\.?|inr|usd|\$|₹)?\s*\d+\b|"
    r"\b(?:pay|transfer|deposit|send)\s+(?:rs\.?|inr|usd|\$|₹)?\s*\d+\s+(?:as|for|to\s+(?:confirm|secure|start|receive))\s+(?:a\s+)?(?:registration|training|security|seat|offer|certificate|internship)\b|"
    r"\b(?:fee|deposit|charges?)\s+is\s+(?:mandatory|required|compulsory)\s+(?:for|to\s+(?:get|receive|start|secure))\s+(?:the\s+)?(?:internship|certificate|selection|offer)\b|"
    r"\bpay\s+(?:money|fees?|charges?|amount)\s+(?:to\s+(?:get|secure|confirm|start)|as\s+a\s+condition)\b|"
    r"\brefundable\s+(?:security\s+)?deposit\s+of\s+(?:rs\.?|inr|usd|\$|₹)?\s*\d+\b"
    r")",
    re.IGNORECASE,
)

# SENSITIVE_INFO_TEXT exclusions: security warnings, standard onboarding
_CREDENTIAL_EXCLUSION_RE = re.compile(
    r"(?:"
    r"\b(?:never|do\s+not|don't|caution|warning|beware)\s+(?:share|disclose|send|give|provide)\s+(?:your\s+)?(?:otp|password|pin)\b|"
    r"\bwe\s+(?:will\s+)?never\s+(?:ask|request)\s+(?:for\s+)?(?:your\s+)?(?:otp|password|pin)\b"
    r")",
    re.IGNORECASE,
)

# SENSITIVE_INFO_TEXT positive demand patterns
_CREDENTIAL_DEMAND_RE = re.compile(
    r"(?:"
    r"\b(?:send|share|provide|disclose|give|submit|enter|forward)\s+(?:your\s+)?(?:net\s*banking\s+password|login\s+password|account\s+password|email\s+password|bank\s+password|otp|one[-\s]time\s+password|aadhaar\s+otp|bank\s+otp|upi\s+pin|atm\s+pin|debit\s+card\s+pin|security\s+pin)\b|"
    r"\b(?:net\s*banking\s+password|aadhaar\s+otp|bank\s+otp|upi\s+pin|atm\s+pin|debit\s+card\s+pin)\s+(?:is\s+)?(?:required|needed|must\s+be\s+shared|must\s+be\s+sent)\b"
    r")",
    re.IGNORECASE,
)

# NO_INTERVIEW_OFFER exclusions: candidate review mentioned
_NO_INTERVIEW_EXCLUSION_RE = re.compile(
    r"\b(?:based\s+on|after\s+reviewing|reviewed)\s+(?:your\s+)?(?:resume|portfolio|github|profile|application|credentials|work)\b",
    re.IGNORECASE,
)

# NO_INTERVIEW_OFFER positive patterns
_NO_INTERVIEW_DEMAND_RE = re.compile(
    r"(?:"
    r"\b(?:selected\s+directly|direct\s+selection|direct\s+appointment|direct\s+hiring|direct\s+offer)\s+without\s+(?:any\s+)?(?:interview|screening|assessment|test|evaluation|rounds?)\b|"
    r"\bguaranteed\s+(?:selection|appointment|offer|internship|placement)\s+without\s+(?:any\s+)?(?:interview|screening|assessment|test|evaluation)\b|"
    r"\binstant\s+(?:selection|offer\s+letter|appointment)\s+without\s+(?:any\s+)?(?:interview|screening|assessment|test)\b|"
    r"\bno\s+interview\s+(?:is\s+)?(?:required|needed)\b.*?\b(?:direct|instant|guaranteed)\s+(?:selection|offer|appointment|hire)\b"
    r")",
    re.IGNORECASE,
)

# HIGH_PRESSURE_URGENCY exclusions: normal application or assignment deadlines
_URGENCY_EXCLUSION_RE = re.compile(
    r"\b(?:application\s+deadline|applications\s+close|submit\s+assignment|assignment\s+deadline|internship\s+starts)\b",
    re.IGNORECASE,
)

# HIGH_PRESSURE_URGENCY positive patterns
_URGENCY_DEMAND_RE = re.compile(
    r"(?:"
    r"\b(?:offer|seat|slot|opportunity)\s+(?:expires|valid|will\s+be\s+cancelled|will\s+be\s+forfeited|cancelled)\s+in\s+(?:the\s+next\s+)?\d+\s*(?:hours?|hrs?|minutes?|mins?)\b|"
    r"\brespond\s+within\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)\s+or\s+(?:your\s+)?(?:offer|seat|slot)\s+(?:is|will\s+be)\s+(?:cancelled|forfeited|given\s+away)\b|"
    r"\bpay\s+within\s+\d+\s*(?:hours?|hrs?|minutes?|mins?)\b|"
    r"\bimmediate\s+(?:payment|transfer|response)\s+required\s+or\s+(?:your\s+)?(?:offer|seat|slot)\s+(?:is\s+)?(?:cancelled|lost|forfeited)\b|"
    r"\bonly\s+\d+\s+(?:seats?|slots?|spots?)\s+(?:left|remaining)\b.*?\b(?:hurry|act\s+now|pay\s+now|transfer\s+now|immediate)\b|"
    r"\bdo\s+not\s+(?:contact|consult|inform|tell)\s+(?:anyone|your\s+college|your\s+parents|the\s+company)\b"
    r")",
    re.IGNORECASE,
)

# UNREALISTIC_STIPEND positive patterns (minimal work / guaranteed effortless payout)
_UNREALISTIC_STIPEND_RE = re.compile(
    r"(?:"
    r"\b(?:earn|stipend\s+of|guaranteed\s+(?:income|payout|stipend|earnings?))\s+(?:of\s+)?(?:rs\.?|inr|usd|\$|₹)?\s*(?:[3-9][\d,]{4,}|\d[\d,]{5,})\s*(?:per\s+(?:day|week|hr|hour|month))?\s*(?:for|with|by)?\s*(?:simple|easy|no|minimal|just\s+\d+\s+hour)\b|"
    r"\b(?:earn|guaranteed)\s+(?:rs\.?|inr|usd|\$|₹)?\s*(?:[1-9][\d,]{4,})\s*(?:daily|weekly)\s*(?:for\s+simple|by\s+typing|for\s+liking|for\s+copy\s*paste|with\s+no\s+(?:skills?|experience))\b|"
    r"\bguaranteed\s+(?:stipend|earnings?|income|payout)\s+of\s+(?:rs\.?|inr|usd|\$|₹)?\s*(?:[3-9][\d,]{4,}|\d[\d,]{5,})\s*(?:per\s+month)?\s*with\s+no\s+(?:skills?(?:\s+or\s+experience)?|experience|effort|work\s+required)\b|"
    r"\b(?:simple\s+typing|data\s+entry|copy\s*paste|ad\s+clicking|watching\s+videos)\s+internship\s+paying\s+(?:rs\.?|inr|usd|\$|₹)?\s*[\d,]+\b|"
    r"\bearn\s+up\s+to\s+(?:rs\.?|inr|usd|\$|₹)?\s*(?:50,000|1,00,000|[\d,]{5,})\s*per\s*(?:day|week)\s*working\s*(?:1|2|a\s+few)\s*hours?\b"
    r")",
    re.IGNORECASE,
)

_PAYMENT_MENTION_IN_SNIPPET_RE = re.compile(
    r"\b(?:pay|payment|fee|fees|deposit|money|rupees|rs|inr|₹|transfer|wire|amount)\b",
    re.IGNORECASE,
)


def _detect_fee_in_text(offer_text: str) -> str | None:
    """Detect clear payment demands within offer text, excluding warnings and no-fee statements."""
    for sentence in _SENTENCE_SPLIT_RE.split(offer_text):
        cleaned = sentence.strip()
        if not cleaned:
            continue
        if _FEE_EXCLUSION_RE.search(cleaned):
            continue
        match = _FEE_DEMAND_RE.search(cleaned)
        if match:
            return cleaned[:150]
    return None


def _detect_credentials_in_text(offer_text: str) -> str | None:
    """Detect explicit requests for passwords, OTPs, PINs, excluding educational warnings."""
    for sentence in _SENTENCE_SPLIT_RE.split(offer_text):
        cleaned = sentence.strip()
        if not cleaned:
            continue
        if _CREDENTIAL_EXCLUSION_RE.search(cleaned):
            continue
        match = _CREDENTIAL_DEMAND_RE.search(cleaned)
        if match:
            return cleaned[:150]
    return None


def _detect_no_interview_offer(offer_text: str) -> str | None:
    """Detect guaranteed selection without screening, excluding portfolio/resume reviews."""
    for sentence in _SENTENCE_SPLIT_RE.split(offer_text):
        cleaned = sentence.strip()
        if not cleaned:
            continue
        if _NO_INTERVIEW_EXCLUSION_RE.search(cleaned):
            continue
        match = _NO_INTERVIEW_DEMAND_RE.search(cleaned)
        if match:
            return cleaned[:150]
    return None


def _detect_high_pressure_urgency(offer_text: str) -> str | None:
    """Detect coercive urgency tactics, excluding standard deadlines."""
    for sentence in _SENTENCE_SPLIT_RE.split(offer_text):
        cleaned = sentence.strip()
        if not cleaned:
            continue
        if _URGENCY_EXCLUSION_RE.search(cleaned):
            continue
        match = _URGENCY_DEMAND_RE.search(cleaned)
        if match:
            return cleaned[:150]
    return None


def _detect_unrealistic_stipend(offer_text: str) -> str | None:
    """Detect conservative heuristic promises of disproportionate compensation for minimal work."""
    for sentence in _SENTENCE_SPLIT_RE.split(offer_text):
        cleaned = sentence.strip()
        if not cleaned:
            continue
        match = _UNREALISTIC_STIPEND_RE.search(cleaned)
        if match:
            return cleaned[:150]
    return None


def _build_executive_summary(
    risk_category: str,
    active_indicators: list[WarningIndicator],
) -> str:
    """Construct an explainable, measured executive summary based on active indicators."""
    if not active_indicators:
        return (
            "No critical red flags or defined scam indicators were identified in the submitted "
            "offer. Routine caution is still advised, as a score of 0 does not constitute a "
            "guarantee of employer authenticity or legitimacy."
        )

    has_fee = any(
        ind.code in (INDICATOR_FEE_UPFRONT_DEMAND, INDICATOR_FEE_SUSPECTED_TEXT)
        for ind in active_indicators
    )
    has_creds = any(
        ind.code in (INDICATOR_SENSITIVE_CREDENTIALS, INDICATOR_SENSITIVE_INFO_TEXT)
        for ind in active_indicators
    )

    if risk_category == RISK_CATEGORY_HIGH:
        reasons: list[str] = []
        if has_fee:
            reasons.append("a demand for upfront candidate payment")
        if has_creds:
            reasons.append("a request for sensitive account security credentials")
        if not reasons:
            reasons.append("multiple cumulative scam warning indicators")
        reasons_text = " and ".join(reasons)
        return (
            f"This offer exhibits critical scam indicators: {reasons_text}. In genuine corporate "
            "internships, compensation flows from employer to worker; conditioning an appointment "
            "on candidate fees or soliciting security credentials indicates significant fraud risk."
        )

    if risk_category == RISK_CATEGORY_POTENTIAL:
        return (
            "This offer exhibits potential warning indicators (such as suspicious phrasing in "
            "the offer text, email domain discrepancies, or unusual hiring claims). Independent "
            "verification with the company is advised before proceeding."
        )

    return (
        "This offer exhibits minor or weak warning signals (such as the recruiter using a free "
        "public webmail provider). While not proof of fraud on their own, independent verification "
        "is recommended."
    )


def _build_unverified_checks(
    cleaned_data: dict[str, Any],
) -> list[dict[str, Any]]:
    """Assemble the list of unverified, inconclusive, or unavailable checks."""
    checks: list[dict[str, Any]] = []

    if cleaned_data.get("credentials_requested") == "not_sure":
        checks.append({
            "check": "credentials_requested",
            "status": "INCONCLUSIVE",
            "reason": (
                "Applicant indicated uncertainty regarding requests for account security "
                "credentials."
            ),
        })

    if cleaned_data.get("personal_documents_requested") == "not_sure":
        checks.append({
            "check": "personal_documents_requested",
            "status": "INCONCLUSIVE",
            "reason": (
                "Applicant indicated uncertainty regarding requests for personal onboarding "
                "documents."
            ),
        })

    if not cleaned_data.get("company_website"):
        checks.append({
            "check": "company_website",
            "status": "NOT_PROVIDED",
            "reason": (
                "Company website was not provided; website syntax and domain comparison "
                "could not be performed."
            ),
        })

    if not cleaned_data.get("recruiter_email"):
        checks.append({
            "check": "recruiter_email",
            "status": "NOT_PROVIDED",
            "reason": (
                "Recruiter email was not provided; email identity and domain checks could "
                "not be performed."
            ),
        })

    # Standard prototype unavailable checks
    checks.append({
        "check": "website_authenticity",
        "status": "UNAVAILABLE",
        "reason": (
            "Automated tools cannot verify external corporate legal ownership or website "
            "authenticity without live external verification."
        ),
    })
    checks.append({
        "check": "recruiter_employment_status",
        "status": "UNAVAILABLE",
        "reason": (
            "Recruiter active employment standing with the named company cannot be verified "
            "by an automated screening tool."
        ),
    })

    return checks


VERIFICATION_ALLOWED_CODES = frozenset({
    INDICATOR_DOMAIN_MISMATCH,
    INDICATOR_RECRUITER_PUBLIC_WEBMAIL,
})


# ---------------------------------------------------------------------------
# Core Risk Engine
# ---------------------------------------------------------------------------

class RiskEngine:
    """Rule-based risk assessment engine for evaluating candidate internship offers."""

    def __init__(self) -> None:
        pass

    def validate_verification_finding(
        self, finding: Any
    ) -> WarningIndicator | None:
        """Safely validate and enforce canonical definitions for external verification findings."""
        if isinstance(finding, WarningIndicator):
            code = finding.code
            if code not in VERIFICATION_ALLOWED_CODES:
                return None
            meta = INDICATOR_DEFINITIONS[code]
            if finding.score_contribution != meta.default_score:
                return None
            if finding.severity != meta.severity:
                return None
            if finding.finding_status != meta.default_finding_status:
                return None
            if not isinstance(finding.supporting_evidence, str) or not finding.supporting_evidence.strip():
                return None
            if not isinstance(finding.explanation, str) or not finding.explanation.strip():
                return None
            if finding.check_availability != CHECK_AVAILABILITY_AVAILABLE:
                return None
            return finding

        if not isinstance(finding, dict):
            return None

        code = finding.get("code")
        if code not in VERIFICATION_ALLOWED_CODES:
            return None

        meta = INDICATOR_DEFINITIONS[code]

        # Enforce canonical score: reject arbitrary score values
        if "score_contribution" in finding and finding["score_contribution"] is not None:
            if finding["score_contribution"] != meta.default_score:
                return None
        score = meta.default_score

        # Enforce canonical severity: reject overridden severity
        if "severity" in finding and finding["severity"] is not None:
            if finding["severity"] != meta.severity:
                return None
        severity = meta.severity

        # Enforce canonical finding status: reject incorrect status
        if "finding_status" in finding and finding["finding_status"] is not None:
            if finding["finding_status"] != meta.default_finding_status:
                return None
        status = meta.default_finding_status

        # Enforce valid supporting evidence
        evidence = finding.get("supporting_evidence")
        if not isinstance(evidence, str) or not evidence.strip():
            return None
        cleaned_evidence = evidence.strip()

        # Enforce valid explanation or use canonical
        explanation = finding.get("explanation")
        if explanation is not None:
            if not isinstance(explanation, str) or not explanation.strip():
                return None
            cleaned_explanation = explanation.strip()
        else:
            cleaned_explanation = meta.default_explanation

        # Enforce check availability
        availability = finding.get("check_availability")
        if availability is not None and availability != CHECK_AVAILABILITY_AVAILABLE:
            return None

        return WarningIndicator(
            code=code,
            name=meta.name,
            severity=severity,
            score_contribution=score,
            finding_status=status,
            supporting_evidence=cleaned_evidence,
            explanation=cleaned_explanation,
            check_availability=CHECK_AVAILABILITY_AVAILABLE,
        )

    def assess(
        self,
        cleaned_data: dict[str, Any],
        verification_findings: list[dict[str, Any] | WarningIndicator] | None = None,
    ) -> RiskAssessmentResult:
        """Evaluate validated assessment payload and compute explainable risk results."""
        raw_indicators: dict[str, WarningIndicator] = {}
        offer_text = cleaned_data.get("offer_text", "")

        # -------------------------------------------------------------------
        # 1. Structured Questionnaire Indicators
        # -------------------------------------------------------------------
        if cleaned_data.get("payment_requested") == "yes":
            amt = cleaned_data.get("payment_amount", "")
            purpose = cleaned_data.get("payment_purpose", "")
            details = cleaned_data.get("payment_purpose_details")
            evidence = f"Payment requested: {amt} (Purpose: {purpose})"
            if details:
                evidence += f" - {details}"

            # Case B: Offer text denial does not cancel student-reported finding;
            # preserve conflicting evidence context without adding duplicate fee penalty.
            no_fee_match = _FEE_EXCLUSION_RE.search(offer_text)
            if no_fee_match:
                conflicting_snippet = no_fee_match.group(0).strip()
                evidence += (
                    f" | Note: Offer text contains conflicting no-fee statement: "
                    f"\"{conflicting_snippet}\""
                )

            raw_indicators[INDICATOR_FEE_UPFRONT_DEMAND] = create_warning_indicator(
                INDICATOR_FEE_UPFRONT_DEMAND,
                supporting_evidence=evidence,
            )

        if cleaned_data.get("credentials_requested") == "yes":
            raw_indicators[INDICATOR_SENSITIVE_CREDENTIALS] = create_warning_indicator(
                INDICATOR_SENSITIVE_CREDENTIALS,
                supporting_evidence=(
                    "Applicant reported requests for account security credentials "
                    "(passwords, OTPs, or banking PINs)."
                ),
            )

        # -------------------------------------------------------------------
        # 2. Heuristic Pattern Detection in Offer Text
        # -------------------------------------------------------------------
        fee_text_snippet = _detect_fee_in_text(offer_text)
        if fee_text_snippet:
            fee_evidence = fee_text_snippet
            if cleaned_data.get("payment_requested") == "no":
                fee_evidence = (
                    f"{fee_text_snippet} | Discrepancy: Candidate reported no payment requested, "
                    "but offer text contains payment demands."
                )
            raw_indicators[INDICATOR_FEE_SUSPECTED_TEXT] = create_warning_indicator(
                INDICATOR_FEE_SUSPECTED_TEXT,
                supporting_evidence=fee_evidence,
            )

        cred_text_snippet = _detect_credentials_in_text(offer_text)
        if cred_text_snippet:
            raw_indicators[INDICATOR_SENSITIVE_INFO_TEXT] = create_warning_indicator(
                INDICATOR_SENSITIVE_INFO_TEXT,
                supporting_evidence=cred_text_snippet,
            )

        no_interview_snippet = _detect_no_interview_offer(offer_text)
        if no_interview_snippet:
            raw_indicators[INDICATOR_NO_INTERVIEW_OFFER] = create_warning_indicator(
                INDICATOR_NO_INTERVIEW_OFFER,
                supporting_evidence=no_interview_snippet,
            )

        urgency_snippet = _detect_high_pressure_urgency(offer_text)
        if urgency_snippet:
            raw_indicators[INDICATOR_HIGH_PRESSURE_URGENCY] = create_warning_indicator(
                INDICATOR_HIGH_PRESSURE_URGENCY,
                supporting_evidence=urgency_snippet,
            )

        stipend_snippet = _detect_unrealistic_stipend(offer_text)
        if stipend_snippet:
            raw_indicators[INDICATOR_UNREALISTIC_STIPEND] = create_warning_indicator(
                INDICATOR_UNREALISTIC_STIPEND,
                supporting_evidence=stipend_snippet,
            )

        # -------------------------------------------------------------------
        # 3. Verification Findings Integration
        # -------------------------------------------------------------------
        if verification_findings:
            seen_verification_codes: set[str] = set()
            for item in verification_findings:
                validated = self.validate_verification_finding(item)
                if validated:
                    if (
                        validated.code in seen_verification_codes
                        or validated.code in raw_indicators
                    ):
                        # Duplicate verification finding rejected
                        continue
                    seen_verification_codes.add(validated.code)
                    raw_indicators[validated.code] = validated

        # -------------------------------------------------------------------
        # 4. Approved Deduplication Rules
        # -------------------------------------------------------------------
        active_indicators = dict(raw_indicators)
        suppressed_records: list[dict[str, Any]] = []

        # Rule 1: Structured payment (+65) supersedes text fee finding (+35)
        if (
            INDICATOR_FEE_UPFRONT_DEMAND in active_indicators
            and INDICATOR_FEE_SUSPECTED_TEXT in active_indicators
        ):
            suppressed = active_indicators.pop(INDICATOR_FEE_SUSPECTED_TEXT)
            suppressed_records.append({
                "code": INDICATOR_FEE_SUSPECTED_TEXT,
                "reason": (
                    "Overlapping payment finding; superseded by structured "
                    "FEE_UPFRONT_DEMAND (+65)."
                ),
                "retained_evidence": suppressed.supporting_evidence,
            })
            # Retain text corroboration within surviving indicator evidence
            surviving = active_indicators[INDICATOR_FEE_UPFRONT_DEMAND]
            merged_evidence = (
                f"{surviving.supporting_evidence} | Text corroboration: "
                f"\"{suppressed.supporting_evidence}\""
            )
            active_indicators[INDICATOR_FEE_UPFRONT_DEMAND] = create_warning_indicator(
                surviving.code,
                supporting_evidence=merged_evidence,
                score_contribution=surviving.score_contribution,
                finding_status=surviving.finding_status,
                explanation=surviving.explanation,
            )

        # Rule 2: Structured credential (+65) supersedes text credential finding (+35)
        if (
            INDICATOR_SENSITIVE_CREDENTIALS in active_indicators
            and INDICATOR_SENSITIVE_INFO_TEXT in active_indicators
        ):
            suppressed = active_indicators.pop(INDICATOR_SENSITIVE_INFO_TEXT)
            suppressed_records.append({
                "code": INDICATOR_SENSITIVE_INFO_TEXT,
                "reason": (
                    "Overlapping credential finding; superseded by structured "
                    "SENSITIVE_CREDENTIALS (+65)."
                ),
                "retained_evidence": suppressed.supporting_evidence,
            })
            surviving = active_indicators[INDICATOR_SENSITIVE_CREDENTIALS]
            merged_evidence = (
                f"{surviving.supporting_evidence} | Text corroboration: "
                f"\"{suppressed.supporting_evidence}\""
            )
            active_indicators[INDICATOR_SENSITIVE_CREDENTIALS] = create_warning_indicator(
                surviving.code,
                supporting_evidence=merged_evidence,
                score_contribution=surviving.score_contribution,
                finding_status=surviving.finding_status,
                explanation=surviving.explanation,
            )

        # Rule 3: Public webmail (+15) strictly suppresses domain mismatch (+20)
        if (
            INDICATOR_RECRUITER_PUBLIC_WEBMAIL in active_indicators
            and INDICATOR_DOMAIN_MISMATCH in active_indicators
        ):
            suppressed = active_indicators.pop(INDICATOR_DOMAIN_MISMATCH)
            suppressed_records.append({
                "code": INDICATOR_DOMAIN_MISMATCH,
                "reason": (
                    "Recruiter uses public webmail; DOMAIN_MISMATCH (+20) suppressed "
                    "to prevent double-penalizing webmail address."
                ),
                "retained_evidence": suppressed.supporting_evidence,
            })

        # Rule 4: Urgency attached only to the same payment demand (+15 suppressed)
        has_active_payment = (
            INDICATOR_FEE_UPFRONT_DEMAND in active_indicators
            or INDICATOR_FEE_SUSPECTED_TEXT in active_indicators
        )
        if INDICATOR_HIGH_PRESSURE_URGENCY in active_indicators and has_active_payment:
            urgency_ind = active_indicators[INDICATOR_HIGH_PRESSURE_URGENCY]
            # If urgency text references payment terms or payment was reported
            if _PAYMENT_MENTION_IN_SNIPPET_RE.search(urgency_ind.supporting_evidence):
                suppressed = active_indicators.pop(INDICATOR_HIGH_PRESSURE_URGENCY)
                suppressed_records.append({
                    "code": INDICATOR_HIGH_PRESSURE_URGENCY,
                    "reason": (
                        "Urgency tactic is attached to payment demand; separate score "
                        "contribution (+15) suppressed."
                    ),
                    "retained_evidence": suppressed.supporting_evidence,
                })
                # Retain evidence in active payment indicator
                target_code = (
                    INDICATOR_FEE_UPFRONT_DEMAND
                    if INDICATOR_FEE_UPFRONT_DEMAND in active_indicators
                    else INDICATOR_FEE_SUSPECTED_TEXT
                )
                surviving = active_indicators[target_code]
                merged = (
                    f"{surviving.supporting_evidence} | Urgency: "
                    f"\"{suppressed.supporting_evidence}\""
                )
                active_indicators[target_code] = create_warning_indicator(
                    surviving.code,
                    supporting_evidence=merged,
                    score_contribution=surviving.score_contribution,
                    finding_status=surviving.finding_status,
                    explanation=surviving.explanation,
                )

        # Rule 5: Guaranteed selection without assessment as part of payment-linked event (+20 suppressed)
        if INDICATOR_NO_INTERVIEW_OFFER in active_indicators and has_active_payment:
            suppressed = active_indicators.pop(INDICATOR_NO_INTERVIEW_OFFER)
            suppressed_records.append({
                "code": INDICATOR_NO_INTERVIEW_OFFER,
                "reason": (
                    "Guaranteed selection is part of payment-linked opportunity; separate "
                    "score contribution (+20) suppressed."
                ),
                "retained_evidence": suppressed.supporting_evidence,
            })
            target_code = (
                INDICATOR_FEE_UPFRONT_DEMAND
                if INDICATOR_FEE_UPFRONT_DEMAND in active_indicators
                else INDICATOR_FEE_SUSPECTED_TEXT
            )
            surviving = active_indicators[target_code]
            merged = (
                f"{surviving.supporting_evidence} | Guaranteed selection note: "
                f"\"{suppressed.supporting_evidence}\""
            )
            active_indicators[target_code] = create_warning_indicator(
                surviving.code,
                supporting_evidence=merged,
                score_contribution=surviving.score_contribution,
                finding_status=surviving.finding_status,
                explanation=surviving.explanation,
            )

        # -------------------------------------------------------------------
        # 5. Score Calculation and Categorization
        # -------------------------------------------------------------------
        raw_score = sum(ind.score_contribution for ind in active_indicators.values())
        risk_score = min(MAX_RISK_SCORE, max(MIN_RISK_SCORE, raw_score))
        risk_category, risk_label = get_risk_category(risk_score)

        active_indicators_list = list(active_indicators.values())
        warning_dicts = [ind.to_dict() for ind in active_indicators_list]
        unverified_dicts = _build_unverified_checks(cleaned_data)
        summary = _build_executive_summary(risk_category, active_indicators_list)

        return RiskAssessmentResult(
            risk_score=risk_score,
            risk_category=risk_category,
            risk_label=risk_label,
            warning_indicators=warning_dicts,
            unverified_checks=unverified_dicts,
            summary=summary,
            score_disclaimer=STANDARD_SCORE_DISCLAIMER,
            suppressed_indicators=suppressed_records,
        )


def assess_offer(
    cleaned_data: dict[str, Any],
    verification_findings: list[dict[str, Any] | WarningIndicator] | None = None,
) -> RiskAssessmentResult:
    """Convenience functional interface for assessing an internship offer."""
    engine = RiskEngine()
    return engine.assess(cleaned_data, verification_findings)
