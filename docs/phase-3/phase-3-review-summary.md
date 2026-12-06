# Phase 3 — Final Review Summary & Architecture Reconciliation
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-008`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Backend Architecture & Core Engine Synthesis  

---

## 1. Executive Summary & Purpose of the Revision

This document provides the definitive architectural synthesis and reconciliation report for **Phase 3 (Backend & Core System Architecture Planning)** of the **Internship Scam Detector** single-page academic prototype, incorporating **Final Precision Corrections (v1.2.1)**.

This revision eliminates technical inaccuracies, clarifies scoring ambiguities, refines domain validation claims, standardizes company reference terminology, narrows critical credential theft triggers, cleanly separates actual warnings from unavailable checks, adopts measured payment explanations, and implements event-specific deduplication.

In strict adherence to project directives:
* **Zero application code was written.**
* No HTML, CSS, JavaScript, or Python implementation files were created.
* No database tables, schemas, or migrations were initialized.
* The prototype remains anchored strictly to the approved single-page scope:
  > **"One page. One purpose. One clear result."**

---

## 2. Master Directory of Reconciled Documentation

### Phase 3 Specifications (`docs/phase-3/`):
* [`backend-architecture.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/backend-architecture.md): Modular Flask factory, thin controllers, layer separation, hostname syntax validation boundaries. (v1.2.1)
* [`api-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/api-specification.md): `POST /api/assess` JSON contract, 8-field indicator schema, separation of warnings from `unverified_checks`, decoupled pillar statuses. (v1.2.1)
* [`risk-engine-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/risk-engine-specification.md): Additive scoring model (0–100), condition-of-selection fee trigger, narrowed credential scope, webmail precedence, event-specific de-duplication. (v1.2.1)
* [`verification-strategy.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/verification-strategy.md): Local curated reference file, hostname syntax validation, domain extraction, standardized statuses. (v1.2.1)
* [`data-and-database-strategy.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/data-and-database-strategy.md): Stateless in-memory execution, formal deferral of SQLite database tables. (v1.2.0)
* [`security-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/security-specification.md): Complete network isolation, SSRF neutralization, text DOM rendering (`textContent`), zero PII in logs. (v1.2.1)
* [`testing-strategy.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/testing-strategy.md): Complete 25 mandatory scenario test cases executed offline via `pytest`. (v1.2.1)
* [`phase-3-review-summary.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/phase-3-review-summary.md): Master 15-item synthesis and audit report. (v1.2.1)

### Central Reference Documents (`docs/`):
* [`PRD.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/PRD.md): Product scope, user persona, data classification, decoupled pillars, explicit exclusions. (v1.3.1)
* [`ARCHITECTURE.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/ARCHITECTURE.md): System architecture, stateless data flow, scoring model, ADRs. (v1.3.1)
* [`RULES.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/RULES.md): Non-negotiable development rules, minimal dependencies, scope enforcement. (v1.2.1)
* [`TASKS.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/TASKS.md): Task tracker and roadmap, status: *Awaiting User Review and Approval*. (v1.4.1)
* [`MEMORY.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/MEMORY.md): Persistent architectural decisions and constraints. (v1.4.1)

---

## 3. Hostname Syntax Validation & Domain Extraction (Correction 1)

### 3.1 Scope of the Initial Website Check
The initial prototype implements strictly local hostname syntax validation and domain extraction:
* Safely extracts the hostname from user-provided URLs (`http://`, `https://`, paths, ports).
* Validates hostname structure (alphanumeric characters `[a-zA-Z0-9-]`, label lengths up to 63 chars, total length up to 253 chars, and dot-separated structure).
* Extracts the domain for cross-comparison with the recruiter email.

### 3.2 Explicit Boundaries & Non-Claims
* Syntax validation does **NOT** establish that the domain has a valid public suffix (no PSL library or external lookups).
* Syntax validation does **NOT** establish that the domain is registered in DNS or points to an active website.
* Syntax validation does **NOT** establish that the website is owned by or affiliated with the hiring company.
* **Website Authenticity** is permanently declared as **`Not Verified`**.
* *Live DNS resolution and external network checks remain formally deferred to future phases (Phase 4+).*

---

## 4. Company Reference-Dataset Terminology & Limits (Correction 2)

* **Standardized Statuses:**
  * `LISTED_IN_REFERENCE_DATASET`: Submitted company name exactly matches a canonical name or documented alias in the local reference dataset (`known_companies.json`).
  * `NOT_FOUND_IN_REFERENCE_DATASET`: Valid, non-empty entity name is not found in the curated local dataset (incurs 0 penalty points).
  * `UNABLE_TO_DETERMINE`: Company name was missing, empty, whitespace-only, invalid type, or the reference dataset was unavailable/invalid.
* **Explicit Limits:**
  * Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset.
  * It does **not** establish legal legitimacy, domain ownership, current operations, recruiter authorization, endorsement, or internship authenticity.
  * A reference dataset match gives **0 score discount** when suspicious red flags are present.

---

## 5. Narrowed Sensitive Credential Indicator (Correction 3)

* **Critical Scope (`SENSITIVE_CREDENTIALS` = +65, `USER_REPORTED`):**
  * Strictly reserved for requests soliciting **account passwords, OTPs, net banking logins, account access codes, or blank cheques**.
* **Standard Onboarding Exemption:**
  * Ordinary onboarding information (e.g., educational certificates, college identity cards, resume, address proof, or government ID copies collected lawfully for employee payroll records) does **not** constitute credential theft and must **never** trigger `SENSITIVE_CREDENTIALS`.
* **Distinction Mechanism:**
  * The legacy combined question (`sensitive_info_requested`) is **retired** and replaced by two separate required fields: `credentials_requested` (`yes`/`no`/`not_sure`, which triggers `SENSITIVE_CREDENTIALS` = +65 when `"yes"`) and `personal_documents_requested` (`yes`/`no`/`not_sure`, evaluated independently with **0 penalty points**).
  * In offer text, regex pattern matching for credential theft keywords (`SENSITIVE_INFO_TEXT` = +35, `DETECTED_IN_TEXT`) triggers only on explicit credential keywords ("password", "OTP", "blank cheque", "UPI PIN", "card PIN"). Standard onboarding document mentions receive **0 penalty points**.

---

## 6. Separation of Warnings from Unavailable Checks (Correction 4)

* **`warning_indicators` Array Mandate:**
  * Contains **ONLY actual triggered findings with positive score contributions** (> 0 points).
  * Never contains zero-point or `UNABLE_TO_ASSESS` entries merely because a check was unavailable.
* **`unverified_checks` Array Mandate:**
  * All missing, unverified, or unavailable checks are structured cleanly in `unverified_checks`.
  * Each entry provides a clear check name, status (`UNAVAILABLE`, `NOT_APPLICABLE`, `NOT_PROVIDED`), and an objective explanation.
* **Schema Integrity:**
  * The 8-field schema (`code`, `name`, `severity`, `score_contribution`, `finding_status`, `supporting_evidence`, `explanation`, `check_availability`) is maintained for actual warnings in `warning_indicators` (with `check_availability: "AVAILABLE"`).

---

## 7. Measured, Evidence-Based Payment Explanations (Correction 5)

* Universal statements ("Legitimate employers never require candidates to transfer money") have been completely replaced across all documentation.
* **Approved Measured Phrasing:**  
  *"A mandatory payment required to obtain an internship, secure selection, begin the role, or receive a promised certificate is a serious warning sign commonly associated with recruitment scams. In genuine corporate internships, compensation flows from employer to worker; conditioning an appointment or certificate on candidate fees is a significant red flag. While some independent educational institutes or certification vendors charge tuition separately, genuine corporate internships do not condition employment on upfront candidate fees."*

---

## 8. Event-Specific De-duplication Logic (Correction 6)

* **Suppression Rule:** Structured questionnaire findings suppress text-detected findings **only when both refer to the same underlying event** (e.g. reported registration fee matching the text fee).
* **Separate Event Principle:** Separate payment or credential demands must not be automatically suppressed merely because they share a category.
* **Prototype Limitation & Conservative De-duplication:** Because the prototype form collects a single reported fee and a single free-form text box without multi-event transaction modeling, the engine conservatively suppresses overlapping text mentions of the reported fee to prevent double-counting, while documenting that itemized multi-event modeling is deferred.

---

## 9. Reconciled Payment Contract & Retired Warning (`PAYMENT_PURPOSE_UNCLEAR` Retired)

* **Superseded Warning:** The provisional advisory indicator `PAYMENT_PURPOSE_UNCLEAR` (+25 points) and legacy field `payment_required_for_opportunity` are **retired** and must not appear in the active scoring design or request contract.
* **Finalized Payment Demand Rule (`FEE_UPFRONT_DEMAND` = +65 points):**
  * `payment_requested` accepts strictly `"yes"` or `"no"` (`"not_sure"` is removed). Its wording establishes whether money is requested as a condition of getting the internship, starting the internship, or receiving the promised certificate.
  * When `payment_requested == "yes"`, `payment_amount` (1–50 chars) and `payment_purpose` (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`) are required, and `payment_purpose_details` (max 200 chars) is optional.
  * `payment_requested == "yes"` maps to `FEE_UPFRONT_DEMAND` (+65 points, `USER_REPORTED`, `High Risk`). `payment_purpose` and `payment_purpose_details` supply context without independently altering the score, and `"other"` is not treated as suspicious automatically.
  * When `payment_requested == "no"`, no payment demand is inferred (0 points), and conditional payment fields must be omitted or `null` (stale non-null values are rejected).

---

## 10. Recruiter Email & Domain-Mismatch Precedence Rule

* **`RECRUITER_PUBLIC_WEBMAIL` (+15, Weak Signal, `INDEPENDENTLY_VERIFIED`):** Free webmail (@gmail.com) is common among freelancers and small teams; on its own, it remains in Low Concern ($15 \le 25$) and does not imply fraud. The `INDEPENDENTLY_VERIFIED` status verifies only the email-provider classification against the local curated public-webmail reference list; it does not verify recruiter identity, employment, authorization to represent the company, or internship authenticity.
* **`DOMAIN_MISMATCH` (+20, Moderate Signal):** Indicates corporate email vs website discrepancy.
* **Precedence Rule:** If recruiter domain is public webmail, emit `RECRUITER_PUBLIC_WEBMAIL` (+15) and **suppress `DOMAIN_MISMATCH`** to avoid double-penalizing the single observation that the recruiter uses Gmail.

---

## 11. Stateless Processing & Database Deferral Confirmation

* **Formal Confirmation:** **SQLite table creation and SQLAlchemy initialization are deferred**.
* The prototype functions completely statelessly in-memory. Zero database schemas, migrations, or tables are created.
* Eliminates privacy liabilities associated with persisting recruiter email addresses or student offer submissions.

---

## 12. Security & Privacy Architecture

* **Strict Content-Type:** Accepts strictly `application/json` (415 error on mismatch).
* **Payload Size Ceiling:** Enforced $1\,\text{MB}$ request limit (`MAX_CONTENT_LENGTH = 1 * 1024 * 1024`).
* **XSS Defense:** Frontend renders all API-returned text excerpts, entity names, and evidence strings strictly using text-based DOM properties (`element.textContent`), never `innerHTML`.
* **Complete Network SSRF Neutralization:** Zero outbound HTTP or DNS socket operations in the prototype completely neutralizes SSRF.
* **Privacy & Logs:** Operational logs record only HTTP status codes, verbs, and latency. User offer texts, recruiter email addresses, and company names are strictly prohibited from log files.

---

## 13. The 25 Mandatory Test Scenarios (Updated Test Strategy)

All 25 test cases in [`testing-strategy.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-3/testing-strategy.md) are calibrated with exact inputs, indicators, scores, and pillar statuses:

1. **Legitimate Corporate Offer:** Listed company, matching corporate email, valid website, standard terms, no fees. Score: **0** (`Low Concern`), `warning_indicators` is empty, `unverified_checks` populated.
2. **Valid Minimal Input:** Required fields only. Score: **0** (`Low Concern`), HTTP 200.
3. **Upfront Fee as Condition of Selection:** `payment_requested == "yes"`, `payment_purpose: "registration"`. Score: **65** (`High Risk`, `FEE_UPFRONT_DEMAND`), measured explanation.
4. **Payment Demand with `other` Purpose Context:** `payment_requested == "yes"`, `payment_purpose: "other"`, optional `payment_purpose_details`. Score: **65** (`High Risk`, `FEE_UPFRONT_DEMAND`; `PAYMENT_PURPOSE_UNCLEAR` retired).
5. **No Mandatory Payment Requested:** `payment_requested == "no"` (unconditioned optional equipment/course excluded). Score: **0** (`Low Concern`), no payment demand inferred.
6. **Sensitive Credentials Demand:** `credentials_requested == "yes"` for passwords/OTPs/banking PINs (`personal_documents_requested` evaluated separately with 0 points). Score: **65** (`High Risk`, `SENSITIVE_CREDENTIALS`).
7. **Fee Mentioned in Offer Text:** Text mentions training fee. Score: **35** (`Potential Concern`, `FEE_SUSPECTED_TEXT`).
8. **Sensitive Credentials in Text:** Text mentions bank password/OTP. Score: **35** (`Potential Concern`, `SENSITIVE_INFO_TEXT`).
9. **Recruiter Public Webmail:** Gmail address, clean terms. Score: **15** (`Low Concern`, `RECRUITER_PUBLIC_WEBMAIL` with `INDEPENDENTLY_VERIFIED` status verifying provider classification only — not recruiter identity, employment, authorization, or internship authenticity).
10. **Domain Mismatch (Corporate):** Website `acme.com` vs recruiter `agency.com`. Score: **20** (`Low Concern`, `DOMAIN_MISMATCH`).
11. **Webmail Suppresses Domain Mismatch:** Website `acme.com` + recruiter Gmail. Score: **15** (`Low Concern`, webmail emitted, mismatch suppressed).
12. **Structured Fee Suppresses Text Fee:** Explicit fee (+65) + text fee (+35) for same fee. Score: **65** (`High Risk`, text fee suppressed).
13. **Structured Credential Suppresses Text Credential:** Explicit credentials (+65) + text credentials (+35). Score: **65** (`High Risk`, text credentials suppressed).
14. **Compound Scam & Score Capping:** 65+65+15+15 capped at **100** (`High Risk`).
15. **Invalid Hostname Syntax Handling:** Malformed website URL. Handled gracefully; `domain_syntax: "Invalid"`, no 500 error.
16. **Missing Optional Information:** Optional fields omitted. Score: **0** (`Low Concern`), listed in `unverified_checks`, `warning_indicators` is empty.
17. **Payload Too Large / Long Input:** Body > 1 MB or text > 10,000 chars rejected with HTTP 413 / 400.
18. **Special Characters & XSS Safety:** `<script>alert('xss')</script>` handled safely without code execution.
19. **Non-ASCII / International Chars:** Hindi/Unicode text processed without encoding errors.
20. **Whitespace-Only Fields Rejected:** Rejected with HTTP 400 Bad Request.
21. **Known Reference Company Match:** Listed company (`LISTED_IN_REFERENCE_DATASET`) gives 0 score discount. Score: **0** (`Low Concern`).
22. **Known High-Risk Pattern Match:** Direct hire (+20) + urgency (+15). Score: **35** (`Potential Concern`).
23. **Empty Request Body:** `{}` rejected with HTTP 400 Bad Request.
24. **Malformed JSON Body:** Malformed JSON rejected with HTTP 400 Bad Request.
25. **Offline Hermetic Execution:** 100% offline pass in < 50ms per test.

---

## 14. Confirmation of Constraints

* **No application code was written:** Zero `.py`, `.html`, `.css`, or `.js` implementation files created.
* **No databases initialized:** Zero SQLite tables or SQLAlchemy models created.
* **No dependencies installed:** Python virtual environment left unpopulated.
* **All revisions confined to documentation:** Reconciled specifications in `docs/phase-3/` and central `docs/`.

---

## 15. Current Status & Next Approved Steps

* **Current Status:** **`Architecture Revised — Awaiting User Review and Approval`**
* **Next Approved Step:** Await user review and authorization. **Do not proceed to implementation until the user explicitly approves Phase 3.**

---
*End of Document `docs/phase-3/phase-3-review-summary.md`*
