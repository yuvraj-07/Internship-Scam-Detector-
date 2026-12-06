# System Architecture Document
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-REF-ARCH`  
**Document Status:** Reconciled Specification — Awaiting Implementation Approval  
**Version:** 1.3.1  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Approved Technology Stack

The prototype architecture is anchored strictly to the approved baseline:

* **Frontend:** Semantic HTML5, Modern Vanilla CSS (CSS Custom Properties, Flexbox, CSS Grid), Vanilla JavaScript (ES6+). Zero heavy frontend frameworks (no React, Vue, or Angular).
* **Backend:** Python 3.10+ with Flask (lightweight RESTful application service).
* **Database:** SQLite 3 (initialization formally deferred for prototype; no tables created).
* **ORM:** SQLAlchemy (initialization formally deferred; no schemas created).
* **Testing:** `pytest` (25 mandatory scenario test cases executed offline and hermetically).

---

## 2. Component Architecture & System Data Flow

```
+───────────────────────────────────────────────────────────────────────────+
| FRONTEND CLIENT (Browser: HTML5 / CSS3 / Vanilla JS)                      |
|  - Render single-page responsive utility layout (Desktop, Tablet, Mobile) |
|  - Enforce client-side validation and neutral choice defaults             |
|  - Manage progressive disclosure for payment queries                      |
|  - Asynchronous form dispatch (Fetch API to /api/assess as JSON)          |
|  - Dynamically render risk score, 4-pillar statuses, and warning cards    |
|  - Render missing/unavailable checks in unverified_checks section         |
|  - Insert dynamic text via element.textContent (Strict XSS neutralization)|
|  - Provide print-friendly stylesheet view (@media print)                  |
+─────────────────────────────────────┬─────────────────────────────────────+
                                      │ HTTP POST /api/assess (Content-Type: application/json)
                                      ▼
+───────────────────────────────────────────────────────────────────────────+
| BACKEND APPLICATION (Python / Flask)                                      |
|  ├── API Routing & Controller Layer (`app/routes/api.py`)                 |
|  │     ├── Input validation and payload bounds ($1 MB ceiling)            |
|  │     └── Request dispatch to assessment services                        |
|  ├── Risk Assessment Engine (`app/services/assessment_service.py`)         |
|  │     ├── Heuristic Text Analyzer (Red flag keyword & pattern matcher)   |
|  │     ├── Domain & Recruiter Verifier (Hostname syntax, webmail classifier)|
|  │     ├── Company Reference Validator (Local seed catalog lookup)        |
|  │     ├── Additive Score Aggregator (0–100 index, capped at 100)         |
|  │     └── Unverified Checks Assembler (Captures missing/unavailable checks)|
|  └── Operational Storage / Persistence (DEFERRED FOR PROTOTYPE)           |
|        └── Transient in-memory request processing (Stateless execution)   |
+───────────────────────────────────────────────────────────────────────────+
```

---

## 3. Database Responsibilities & Persistence Deferral

### 3.1 Stateless Execution for Initial Prototype
* **Stateless Assessment:** The prototype functions completely as a stateless request-response service. The user enters data, receives an assessment in the same HTTP response, and can print or reset the result.
* **No User Accounts or Saved History:** There is no user profile, login, or historical scan retrieval on the client.
* **Formal Persistence Decision:** Database persistence for assessment records is **deferred**. The backend will not create or populate database tables simply because SQLite is in the stack. 
* **If Approved in Future Phases:** Any future persistence will strictly store non-PII operational aggregates (timestamp, provisional score, category, triggered indicator codes) for academic analysis. It must **never** store recruiter email addresses, recruiter names, or complete offer texts.

---

## 4. Risk Assessment Engine Architecture

### 4.1 The Four Decoupled Verification Pillars
The engine evaluates four distinct, decoupled pillars. Verification results are displayed independently from the risk score:

1. **Company Existence:** Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset (`known_companies.json`).  
   *Terminology:* `LISTED_IN_REFERENCE_DATASET`, `NOT_FOUND_IN_REFERENCE_DATASET`, `UNABLE_TO_DETERMINE`.  
   *Critical Rule:* A company match indicates only that the name matches a documented entry in an offline reference catalog. It does **not** establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity. It provides **0 score discount**.
2. **Website & Domain Identity:** Evaluates hostname syntax and extracts domain for cross-check with recruiter email. Live DNS resolution is deferred to future releases. Hostname syntax validation does not verify public suffix validity, DNS registration, active web hosting, or ownership. Website Authenticity is permanently labeled `Not Verified`.
3. **Recruiter Identity:** Compares recruiter email domain against website domain and identifies public webmail providers (`@gmail.com`). Public webmail is a **weak warning indicator** (+15) and never independently establishes fraud. (MX record lookups are excluded).
4. **Internship Offer Credibility:** Heuristic analysis of the offer text and questionnaire answers for coercive tactics, upfront fees, unrealistic terms, or credential harvesting.

### 4.2 Standardized Finding Status Taxonomy
All indicators use strict taxonomy:
* `USER_REPORTED`: Explicit structured form selection by student (self-reported, not verified fact).
* `DETECTED_IN_TEXT`: Regex / keyword pattern matched inside offer text.
* `INDEPENDENTLY_VERIFIED`: Factual lookup against curated reference dataset.
* `UNABLE_TO_ASSESS`: Insufficient information or omitted field. Assigned exclusively to inconclusive or omitted checks inside `unverified_checks` or pillar status cards.

### 4.3 Additive Severity Scoring Model
The Risk Score (0–100) is computed additively from evidence-backed suspicious indicators up to a maximum cap of 100:

* **Score Starts at 0.** (A score of 0 indicates no detected indicators, not guaranteed legitimacy).
* **Indicators:**
  * Mandatory upfront fee demand (`FEE_UPFRONT_DEMAND`): **+65 points** (Triggered when `payment_requested == "yes"` — recruiter requests money as a condition of getting the internship, starting the role, or receiving the promised certificate; `payment_purpose` and optional `payment_purpose_details` supply context without independently determining score; independently triggers High Risk).
  * No mandatory payment demand (`payment_requested == "no"`): **0 points** (No payment demand inferred; when `payment_requested == "yes"`, selecting `payment_purpose == "other"` carries no separate unclear-purpose penalty).
  * Sensitive credential harvesting (`SENSITIVE_CREDENTIALS`): **+65 points** (Triggered by `credentials_requested == "yes"` — strictly account passwords, OTPs, net banking logins, access codes, blank cheques; independently triggers High Risk; separate `personal_documents_requested` contributes **0 points**).
  * Suspected fee mentioned in text (`FEE_SUSPECTED_TEXT`): **+35 points** (Triggers Potential Concern).
  * Suspected credential request in text (`SENSITIVE_INFO_TEXT`): **+35 points** (Moderate indicator; strictly account security secrets, excludes blank cheques).
  * Recruiter corporate domain mismatch (`DOMAIN_MISMATCH`): **+20 points** (Moderate indicator; `DERIVED_FROM_SUBMITTED_INPUT`).
  * Public webmail recruiter (`RECRUITER_PUBLIC_WEBMAIL`): **+15 points** (Weak indicator; `INDEPENDENTLY_VERIFIED`; remains Low Concern in isolation).
  * Direct appointment without interview (`NO_INTERVIEW_OFFER`): **+20 points** (Moderate indicator).
  * Coercive urgency tactics (`HIGH_PRESSURE_URGENCY`): **+15 points** (Weak indicator).
  * Unrealistic stipend guarantee (`UNREALISTIC_STIPEND`): **+15 points** (Weak indicator).
* **Precedence & Verification Ingestion Rules:**
  * Verification findings accept only `DOMAIN_MISMATCH` (+20, Moderate) and `RECRUITER_PUBLIC_WEBMAIL` (+15, Weak); arbitrary scores, overridden severities, and non-verification codes are safely rejected.
  * If recruiter domain is public webmail, emit `RECRUITER_PUBLIC_WEBMAIL` and **suppress** `DOMAIN_MISMATCH`.
  * If structured fee is confirmed for an underlying event, **suppress** text fee regex match for that same event.
  * If structured credentials are confirmed, **suppress** text credentials regex match.
* **Categories (Preserved from Phase 2):**
  * `0–25`: Low Concern / Likely Credible
  * `26–60`: Potential Concern / Proceed with Caution
  * `61–100`: High Risk / Significant Scam Indicators

### 4.4 The 8-Field Warning Indicator Model & Unverified Checks Separation
* **`warning_indicators`:** Contains **ONLY actual triggered findings with positive score contributions** (> 0 points). Missing or unavailable checks are never emitted as scored indicators.
* Every warning indicator conforms to the 8-field schema: `code`, `name`, `severity`, `score_contribution`, `finding_status`, `supporting_evidence`, `explanation` (measured and evidence-based), `check_availability` (`AVAILABLE`).
* **`unverified_checks`:** Contains structured entries for checks that were not completed or unavailable, each with check identifier, status (`UNAVAILABLE`, `NOT_APPLICABLE`, `NOT_PROVIDED`), and objective reason.

---

## 5. Security, Privacy & File Upload Scope

### 5.1 Privacy & Data Classification
* **Category A (Data Collected):** Explicit user inputs only. Passwords, bank credentials, and national IDs (Aadhaar, SSN, PAN) are strictly rejected.
* **Category B (Data Temporarily Processed):** Processed strictly in transient memory during request execution.
* **Category C (Data Persistently Stored):** Zero complete submissions, offer texts, or recruiter contact details stored. Operational error logs retain only system status codes.

### 5.2 Complete Network Isolation & SSRF Neutralization
* The prototype makes zero outbound network calls (no HTTP crawling, no live DNS socket queries, no external PSL lookups).
* This completely eliminates SSRF vulnerabilities.

### 5.3 Initial Scope File-Upload Exclusion
* The initial working prototype API is strictly `application/json`.
* File uploads (`evidence_file`) and `multipart/form-data` are excluded from the initial prototype scope.

---

## 6. Architectural Decision Records (ADRs)

* **ADR-01: Single-Page Stateless REST Architecture:** Eliminates session tracking, user registration, and authentication overhead.
* **ADR-02: Decoupling of Verification Status from Risk Score:** Prevents false trust when legitimate corporate names are impersonated. A real company name does not reduce a score if fee demands exist.
* **ADR-03: Deferral of Live DNS Resolution & Hostname Syntax Validation:** Replaces unreliable, blocking `socket.getaddrinfo()` thread-worker pools with robust local hostname syntax validation and domain extraction.
* **ADR-04: Database Persistence Deferred:** Full database logging of user submissions is deferred to avoid retaining user-submitted recruiter details without an active operational requirement.
* **ADR-05: Scope Refinement — JSON-Only Endpoint:** Excludes file uploads and multipart parsing from the initial working prototype to prioritize reliable text-based heuristic evaluation.
* **ADR-06: Webmail-Domain Precedence Rule:** Emits `RECRUITER_PUBLIC_WEBMAIL` and suppresses `DOMAIN_MISMATCH` to prevent double-penalizing users for webmail recruiter addresses.
* **ADR-07: Narrowed Credential Theft Scope & Two-Field Split:** Retires the legacy combined `sensitive_info_requested` field in favor of separate `credentials_requested` and `personal_documents_requested` inputs; restricts `SENSITIVE_CREDENTIALS` to passwords, OTPs, net banking logins, and blank cheques (`credentials_requested == "yes"`), exempting standard onboarding personal documentation (`personal_documents_requested`).
* **ADR-08: Separation of Warnings and Unverified Checks:** Mandates that `warning_indicators` contains only findings with positive score contributions, isolating missing and unavailable checks inside `unverified_checks`.
* **ADR-09: Reconciled Request Field Contract (Stages 2–2.2):** Standardizes optional `duration` and `stipend` (retiring `internship_duration` and `stipend_info`), restricts `payment_requested` to `yes`/`no`, replaces free-text/ambiguous purpose rules with structured `payment_purpose` (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`) plus optional `payment_purpose_details`, and retires `payment_required_for_opportunity` and `PAYMENT_PURPOSE_UNCLEAR`.

---
*End of Document `docs/ARCHITECTURE.md`*
