# Phase 3 — API Specification: Internship Scam Detector
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-002`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Endpoint Design & Request-Response Contracts  

---

## 1. API Design Overview

The application exposes a lightweight, strictly typed RESTful API designed to service the single-page web interface.

### General Endpoint Principles:
* **Base URL:** `/api`
* **Transport:** HTTPS in production, HTTP for local development (`http://127.0.0.1:5000/api`).
* **Content Negotiation:** Accepts strictly `application/json`. Responds with `application/json`.
* **Statelessness:** The endpoint computes assessments dynamically without relying on user sessions, cookies, or database state.
* **No File Uploads in Initial Scope:** The initial API contract processes structured form inputs and pasted offer text. File upload endpoints and `multipart/form-data` are completely excluded.
* **Hermetic Local Execution:** All verification operations (hostname syntax validation, local seed lookup, regex heuristic analysis) execute in-memory with zero live outbound network calls.

---

## 2. Core Endpoint: `POST /api/assess`

Evaluates the credibility of an internship offer based on structured inputs, recruiter identifiers, offer text, and explicit questionnaire answers.

### 2.1 Request Headers & Transport Limits
| Requirement | Value | Enforcement |
| :--- | :--- | :--- |
| `Content-Type` | `application/json` | **Required** (Unsupported types rejected with `415 Unsupported Media Type`) |
| `Accept` | `application/json` | Recommended |
| Request Payload Limit | `1 MB` (`1,048,576` bytes) | Enforced via `MAX_CONTENT_LENGTH` (`413 Request Entity Too Large`) |
| Execution Persistence | Stateless (In-Memory) | Submitted requests are processed transiently and never written to a database or operational logs |

---

### 2.2 Request Payload Specification

```json
{
  "company_name": "Acme Technologies Pvt Ltd",
  "company_website": "https://www.acmetech.com",
  "recruiter_name": "Priya Sharma",
  "recruiter_email": "priya.hr@gmail.com",
  "internship_role": "Software Engineering Intern",
  "duration": "3 Months",
  "stipend": "₹15,000 / month",
  "offer_text": "Dear Candidate, We are pleased to offer you the internship role. However, you must transfer Rs 2,500 for mandatory registration and training materials as a condition of appointment.",
  "payment_requested": "yes",
  "payment_amount": "₹2,500",
  "payment_purpose": "registration",
  "payment_purpose_details": "Requested for mandatory registration and training materials",
  "credentials_requested": "no",
  "personal_documents_requested": "no"
}
```

#### Field-Level Request Schema & Constraints:

| Field Name | Type | Requirement | Constraints & Validation Rules |
| :--- | :--- | :--- | :--- |
| `company_name` | String | **Required** | $2 \le \text{trimmed length} \le 150$. Supports Unicode/Hindi text; rejects empty or whitespace-only input. |
| `company_website`| String | Optional | Max 255 trimmed chars. Evaluated locally via HTTP/HTTPS URL or hostname syntax validation and domain extraction (e.g. `acmetech.com` or `https://www.acmetech.com`). Rejects whitespace-only input; omitted/`null` normalizes to `None`. |
| `recruiter_name` | String | Optional | Max 100 trimmed chars. Rejects whitespace-only input if supplied; omitted/`null` normalizes to `None`. |
| `recruiter_email`| String | Optional | Max 150 trimmed chars. Local email syntax validation (no DNS/MX lookups). Rejects whitespace-only input; omitted/`null` normalizes to `None`. |
| `internship_role`| String | **Required** | $2 \le \text{trimmed length} \le 120$. Non-empty job designation. |
| `duration`| String | Optional | Max 50 trimmed chars. Rejects whitespace-only input if supplied; omitted/`null` normalizes to `None`. |
| `stipend` | String | Optional | Max 100 trimmed chars. Rejects whitespace-only input if supplied; omitted/`null` normalizes to `None`. |
| `offer_text` | String | **Required** | $30 \le \text{trimmed length} \le 10,000$. Substantive offer narrative. |
| `payment_requested` | String | **Required** | Must be one of: `"yes"`, `"no"` (`"not_sure"` is not accepted). Explicit choice mandatory; no default. Captures whether the recruiter asks the candidate to pay money as a condition of getting the internship, starting the internship, or receiving the promised certificate. |
| `payment_amount` | String | **Conditional** | Required if `payment_requested == "yes"` ($1 \le \text{trimmed length} \le 50$). Must be omitted or `null` when `payment_requested == "no"` (non-null stale values are rejected). |
| `payment_purpose` | String | **Conditional** | Required if `payment_requested == "yes"`. Structured enum: `"registration"`, `"training"`, `"equipment"`, `"certificate"`, `"independent_course"`, `"other"` (`"not_sure"` is not accepted). Supplies context without independently determining score; must be omitted or `null` when `payment_requested == "no"` (non-null stale values are rejected). |
| `payment_purpose_details` | String | **Optional (Conditional)** | Optional string when `payment_requested == "yes"` (max 200 trimmed chars; rejects whitespace-only; preserves trimmed explanation). Must be omitted or `null` when `payment_requested == "no"` (non-null stale values are rejected). |
| `credentials_requested` | String | **Required** | Must be one of: `"yes"`, `"no"`, `"not_sure"`. No default; explicit choice mandatory. Specifically captures requests for account passwords, OTPs, net banking logins, PINs, access codes, or blank cheques. |
| `personal_documents_requested` | String | **Required** | Must be one of: `"yes"`, `"no"`, `"not_sure"`. No default; explicit choice mandatory. Separately captures requests for personal/onboarding documents (resume, college ID, educational certificates, address proof, or lawful HR/payroll ID copies). |

> [!NOTE]
> **Two-Field Credential vs. Personal Document Separation & Retired Fields:**  
> The retired combined field `sensitive_info_requested` has been replaced by two independent required fields: `credentials_requested` (security secrets and financial credentials that trigger `SENSITIVE_CREDENTIALS` when `"yes"`) and `personal_documents_requested` (standard onboarding documents that do **not** constitute credential theft and must never trigger `SENSITIVE_CREDENTIALS`).  
> Legacy request field names (`internship_duration`, `stipend_info`, `sensitive_info_requested`, and `payment_required_for_opportunity`) are **retired** and rejected as unexpected fields by strict payload allowlisting.

---

### 2.3 Successful Response Specification ($200\text{ OK}$)

```json
{
  "assessment_id": "8f3b2a19-9c52-4a78-9b81-d2b38f8e02d4",
  "timestamp": "2026-11-27T17:15:00Z",
  "risk_score": 80,
  "risk_category": "high",
  "risk_label": "High Risk / Significant Scam Indicators",
  "summary": "This offer exhibits critical scam indicators: a demand for upfront candidate payment. In genuine corporate internships, compensation flows from employer to worker; conditioning an appointment on candidate fees or soliciting security credentials indicates significant fraud risk.",
  "impersonation_notice": "A company named 'Tata Consultancy Services Limited' matches a documented entry in the local Indian company reference dataset. However, the recruiter used a free public webmail service (gmail.com). A name match in a local reference dataset does NOT establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.",
  "score_disclaimer": "The risk score is an explainable heuristic screening index based on submitted information and pattern analysis. A score of 0 means no defined indicators were triggered; it does NOT guarantee legitimacy or legal authenticity.",
  "verification_pillars": {
    "company_existence": {
      "status": "LISTED_IN_REFERENCE_DATASET",
      "source": "Curated offline Indian company reference dataset (known_companies.json)",
      "matched_company_id": "comp_tcs_001",
      "match_type": "canonical",
      "matched_name": "Tata Consultancy Services Limited",
      "official_domains": [
        {
          "domain": "tcs.com",
          "published_url": "https://www.tcs.com",
          "designation": "Domain designated as official corporate website in cited company source",
          "source_ids": ["src_tcs_ar_2025_26"]
        }
      ],
      "sources": [ "..." ],
      "details": "Company name 'Tata Consultancy Services Limited' matched an entry in the local reference dataset (comp_tcs_001). Note: A reference dataset match indicates only that this name appears in the local reference catalog; it does NOT establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity."
    },
    "website_identity": {
      "domain_syntax": "VALID",
      "hostname": "www.tcs.com",
      "domain_relationship": "SUPPRESSED_BY_PUBLIC_WEBMAIL",
      "website_authenticity": "NOT_VERIFIED",
      "details": "A syntactically valid hostname was extracted. Website ownership, availability, and authenticity have not been verified."
    },
    "recruiter_identity": {
      "email_syntax": "VALID",
      "email_domain": "gmail.com",
      "provider_classification": "LISTED_PUBLIC_WEBMAIL",
      "domain_relationship": "SUPPRESSED_BY_PUBLIC_WEBMAIL",
      "domain_comparison": "Public webmail provider",
      "explanations": { "..." },
      "details": "Email domain 'gmail.com' matched 'Google — Gmail' in the local curated public-webmail reference dataset. Note: Offline screening cannot verify recruiter identity, employment, or authorization."
    },
    "offer_credibility": {
      "status": "Critical Red Flag",
      "details": "Critical behavioral warning indicators identified (Mandatory Upfront Fee Demand). Conditioning selection on candidate fees or soliciting security credentials represents a severe recruitment risk."
    }
  },
  "warning_indicators": [
    {
      "code": "FEE_UPFRONT_DEMAND",
      "name": "Mandatory Upfront Fee Demand",
      "severity": "Critical",
      "score_contribution": 65,
      "finding_status": "USER_REPORTED",
      "supporting_evidence": "Payment requested: ₹2,500 (Purpose: registration)",
      "explanation": "A mandatory payment required to obtain an internship, secure selection, begin the role, or receive a promised certificate is a serious warning sign. While some training institutes charge tuition independently, genuine corporate internship appointments do not condition employment on upfront candidate fees.",
      "check_availability": "AVAILABLE"
    },
    {
      "code": "RECRUITER_PUBLIC_WEBMAIL",
      "name": "Public Webmail Domain Used by Recruiter",
      "severity": "Weak",
      "score_contribution": 15,
      "finding_status": "INDEPENDENTLY_VERIFIED",
      "supporting_evidence": "priya.hr@gmail.com",
      "explanation": "Domain classification against the local curated public-webmail provider list confirms gmail.com is a free public webmail provider, whereas corporate recruiters typically write from company domains. This verifies only the email provider classification; it does NOT verify the recruiter's identity, employment, authorization to represent the company, or the authenticity of the internship offer.",
      "check_availability": "AVAILABLE"
    }
  ],
  "unverified_checks": [
    {
      "check": "website_authenticity",
      "status": "UNAVAILABLE",
      "reason": "Automated tools cannot verify external corporate legal ownership or website authenticity without live external verification."
    },
    {
      "check": "physical_workplace_address",
      "status": "UNAVAILABLE",
      "reason": "No verifiable physical workplace address was cross-referenced from the offer text."
    },
    {
      "check": "recruiter_employment_status",
      "status": "UNAVAILABLE",
      "reason": "Recruiter active employment standing with the named company cannot be verified by an automated screening tool."
    }
  ],
  "suppressed_indicators": [],
  "recommendations": [
    "Do NOT transfer any money or provide account credentials under any circumstance.",
    "Independently locate the official company website and contact their verified HR department directly.",
    "Verify the recruiter's employment and authorization through official corporate channels.",
    "Consult your college placement cell or faculty mentor before responding or signing documents."
  ]
}
```

---

### 2.4 The Standardized 8-Field Warning Indicator Schema

> [!IMPORTANT]
> **Separation of Warnings from Unavailable Checks:**  
> The `warning_indicators` list contains **ONLY actual triggered findings with positive score contributions** (> 0 points). Missing or unavailable checks are **never** emitted as scored warning indicators; they are represented exclusively in `unverified_checks`.

Every warning indicator in the `warning_indicators` array conforms strictly to the following 8-field schema:

| # | Field Name | Type | Allowed Values / Constraints | Description |
| :- | :--- | :--- | :--- | :--- |
| 1 | `code` | String | e.g. `FEE_UPFRONT_DEMAND`, `RECRUITER_PUBLIC_WEBMAIL`, `DOMAIN_MISMATCH` | Unique machine-readable indicator identifier. |
| 2 | `name` | String | Human-readable title | Formal display title of the red flag indicator. |
| 3 | `severity` | String | `"Critical"`, `"Moderate"`, `"Weak"` | Risk tier indicating indicator impact. |
| 4 | `score_contribution`| Integer| Positive integer (e.g., `65`, `35`, `20`, `15`) | Points added to the cumulative risk score. |
| 5 | `finding_status` | String | `"USER_REPORTED"`, `"DETECTED_IN_TEXT"`, `"INDEPENDENTLY_VERIFIED"`, `"DERIVED_FROM_SUBMITTED_INPUT"` | Strict source attribution. User selections/self-reported inputs are `USER_REPORTED` (not verified facts); regex matches are `DETECTED_IN_TEXT`; local curated reference-list classifications (such as matching a domain against the public-webmail provider list for `RECRUITER_PUBLIC_WEBMAIL`) are `INDEPENDENTLY_VERIFIED` (verifying provider classification only); comparisons between submitted inputs (such as domain mismatch between recruiter email and website) are `DERIVED_FROM_SUBMITTED_INPUT`. |
| 6 | `supporting_evidence`| String | Verbatim input or matched text snippet | Sanitized evidence snippet showing what triggered the check. |
| 7 | `explanation` | String | Plain-language explanation | Measured, evidence-based narrative explaining why this indicator is a concern. |
| 8 | `check_availability` | String | `"AVAILABLE"` | Operational availability state of the underlying evaluation logic. (Active warnings always reflect `"AVAILABLE"`). |

---

### 2.5 Verification Pillars Specification

The 4 verification pillars report factual attributes independently of the risk score:

1. **`company_existence`**:
   * `status`: `"LISTED_IN_REFERENCE_DATASET"` | `"NOT_FOUND_IN_REFERENCE_DATASET"` | `"UNABLE_TO_DETERMINE"`.
   * `source`: Curated offline seed catalog (`known_companies.json`).
   * `details`: Explains that the check determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset, provides **0 score discount**, and does NOT establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.
2. **`website_identity`**:
   * `domain_syntax`: `"VALID"` | `"INVALID"` | `"NOT_PROVIDED"` | `"UNAVAILABLE"`.
   * `hostname`: Extracted normalized hostname or `null`.
   * `domain_relationship`: `"STRUCTURALLY_RELATED"` | `"POTENTIAL_MISMATCH"` | `"SUPPRESSED_BY_PUBLIC_WEBMAIL"` | `"NOT_COMPARABLE"` | `"UNABLE_TO_DETERMINE"`.
   * `website_authenticity`: `"NOT_VERIFIED"` (Prominently declared; automated tools cannot verify legal corporate ownership).
   * `details`: Explanatory context noting that syntax validation and domain extraction do not verify public suffix validity, DNS registration, active hosting, or ownership.
3. **`recruiter_identity`**:
   * `email_syntax`: `"VALID"` | `"INVALID"` | `"NOT_PROVIDED"`.
   * `email_domain`: Extracted lowercase email domain or `null`.
   * `provider_classification`: `"LISTED_PUBLIC_WEBMAIL"` | `"NOT_LISTED_IN_REFERENCE_DATASET"` | `"NOT_PROVIDED"` | `"UNABLE_TO_DETERMINE"`.
   * `domain_relationship`: `"STRUCTURALLY_RELATED"` | `"POTENTIAL_MISMATCH"` | `"SUPPRESSED_BY_PUBLIC_WEBMAIL"` | `"NOT_COMPARABLE"` | `"UNABLE_TO_DETERMINE"`.
   * `domain_comparison`: `"Corporate domain alignment observed"` | `"Domain mismatch observed"` | `"Public webmail provider"` | `"Unable to assess"`.
   * `explanations` & `details`: Structured and unified explanatory context including recruiter employment/authorization limitations.
4. **`offer_credibility`**:
   * `status`: `"Critical Red Flag"` | `"Potential Concern"` | `"No Red Flags Detected"`.
   * `details`: Summary of behavioral findings (noting that absence of detected red flags does not guarantee offer authenticity).

---

### 2.6 The `unverified_checks` Array Specification

Checks that are unverified, unavailable, or missing are returned in the `unverified_checks` array. Each entry provides:
* `check`: Identifier of the unperformed or inconclusive check (e.g. `website_authenticity`, `recruiter_employment_status`, `physical_workplace_address`).
* `status`: `"UNAVAILABLE"` | `"NOT_PROVIDED"` | `"UNABLE_TO_ASSESS"` | `"INCONCLUSIVE"`.
* `reason`: Clear, objective explanation of why the check was not completed.

---

## 3. Error Response Specifications

All error responses follow a unified, sanitized JSON envelope (`{"error": {"code": ..., "message": ...}}`), never exposing stack traces, internal file paths, or submitted user values:

### 3.1 Malformed JSON or Missing Body ($400\text{ Bad Request}$)
Triggered when the request body is missing, empty, invalid UTF-8, or malformed JSON.

```json
{
  "error": {
    "code": "invalid_json",
    "message": "Malformed JSON request body."
  }
}
```

### 3.2 Client Validation Error ($400\text{ Bad Request}$)
Triggered when required fields are missing, unexpected fields are present, character bounds are violated, or questionnaire choices are invalid.

```json
{
  "error": {
    "code": "validation_error",
    "message": "The submitted assessment data contains invalid or missing fields.",
    "field_errors": {
      "payment_requested": "Payment requested is required (must be one of: yes, no).",
      "offer_text": "Offer text must be at least 30 characters long."
    }
  }
}
```

### 3.3 Not Found / Method Not Allowed ($404$ / $405$)
```json
{
  "error": {
    "code": "method_not_allowed",
    "message": "The requested method is not allowed for this resource."
  }
}
```

### 3.4 Unsupported Media Type ($415\text{ Unsupported Media Type}$)
Triggered when `Content-Type` is not `application/json`.

```json
{
  "error": {
    "code": "unsupported_media_type",
    "message": "Content-Type must be application/json."
  }
}
```

### 3.5 Payload Size Exceeded ($413\text{ Payload Too Large}$)
Triggered when the request body exceeds $1\,\text{MB}$ (`1,048,576` bytes).

```json
{
  "error": {
    "code": "request_entity_too_large",
    "message": "The request payload exceeds the maximum allowed limit."
  }
}
```

### 3.6 Internal Processing Error ($500\text{ Internal Server Error}$)
Triggered on unhandled backend exceptions. Stack traces, file paths, and submitted offer/PII data are suppressed from both client responses and operational logs.

```json
{
  "error": {
    "code": "internal_server_error",
    "message": "An internal server error occurred."
  }
}
```

---

## 4. Diagnostic Endpoint: `GET /api/health`

Used for monitoring and automated test verification.

* **Method:** `GET`
* **Response ($200\text{ OK}$):**
  ```json
  {
    "status": "ok"
  }
  ```

---
*End of Document `docs/phase-3/api-specification.md`*
