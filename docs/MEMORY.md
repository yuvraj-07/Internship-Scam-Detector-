# Antigravity Persistent Project Memory
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-REF-MEMORY`  
**Current Phase:** Stage 6 QA Complete Baseline — Stage 6.1 Guided Redesign Next  
**Phase Status:** Backend Frozen; Initial Frontend Implemented; Stage 6.1 Approved (Not Implemented)  
**Last Updated:** 2026-12-06  
**Version:** 1.5.0  

---

## 1. Project Summary
The **Internship Scam Detector** is an academic project developing a focused web-based utility to help university students assess whether an internship offer appears credible or contains fraud/scam indicators. The system analyzes company information, website domains, recruiter email addresses, offer text descriptions, and fee/credential requests to produce an explainable 0–100 heuristic risk score, a 4-pillar verification breakdown, and actionable safety recommendations.

---

## 2. Current Approved Product Direction
* **Core Philosophy:** **"One page. One purpose. One clear result."**
* **Form Factor:** Strictly a single-page web utility. The entire workflow (orientation $\to$ form input $\to$ submission $\to$ result exploration $\to$ print report) occurs on one vertical page without multi-page routing.
* **Target Audience:** College students and early-career applicants. (Campus placement cells are potential future stakeholders/advisors, not direct users of this prototype).
* **Zero Barrier to Entry:** No user accounts, registration, login, student dashboard, or administrative portals.
* **Privacy & Data Governance:** Structured into three categories:
  * Category A (Collected): Explicit user inputs only; no passwords, banking credentials, or unnecessary identity documents.
  * Category B (Temporarily Processed): In-memory analysis pipeline during request lifecycle.
  * Category C (Persistently Stored): No permanent storage of complete submissions, recruiter contact details, or offer text. Database logging is deferred for the prototype.

---

## 3. Approved Technology Stack
* **Frontend:** Semantic HTML5, Modern Vanilla CSS (tokens, grid, flexbox), Vanilla JavaScript (ES6+). Zero heavy frameworks (no React, Vue, or Angular).
* **Backend:** Python 3.10+ with Flask (lightweight RESTful API service).
* **Database:** SQLite 3 (initialization formally deferred for prototype; no tables created).
* **ORM:** SQLAlchemy (initialization formally deferred; no schemas created).
* **Testing:** `pytest` (25 mandatory scenario test cases planned).

---

## 4. Finalized Phase 3 Architectural Decisions (v1.2.1)
1. **Additive Severity Scoring Model:** Score begins at $0$ and accumulates points strictly for evidence-backed red flags, capped at $100$. A score of 0 means no defined indicators were detected; it does not guarantee legitimacy.
2. **Approved Risk Categories Preserved:**
   * `0–25`: Low Concern / Likely Credible
   * `26–60`: Potential Concern / Proceed with Caution
   * `61–100`: High Risk / Significant Scam Indicators
3. **Exact Indicator Calibration & Conditions:**
   * Mandatory fee demand (`FEE_UPFRONT_DEMAND`): **+65 points** (triggered when `payment_requested == "yes"` — recruiter asks for money as a condition of getting the internship, starting the internship, or receiving the promised certificate; `payment_purpose` and optional `payment_purpose_details` provide context without independently determining score; independently triggers High Risk).
   * No mandatory payment (`payment_requested == "no"`): **0 points** (no payment demand inferred; when `payment_requested == "yes"`, selecting `payment_purpose == "other"` carries no separate unclear-purpose penalty).
   * **Reconciled Request Field Names (Stages 2–2.2):** Active request contract uses `duration` (replaces retired `internship_duration`), `stipend` (replaces retired `stipend_info`), separate `credentials_requested` and `personal_documents_requested` (replaces retired `sensitive_info_requested`), `payment_requested` (`yes`/`no` only), required conditional `payment_amount` + structured `payment_purpose` (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`), and optional `payment_purpose_details` (max 200 chars). Retired fields (`internship_duration`, `stipend_info`, `sensitive_info_requested`, `payment_required_for_opportunity`) and retired indicator `PAYMENT_PURPOSE_UNCLEAR` are excluded from active contracts.
   * Sensitive credential harvesting (`SENSITIVE_CREDENTIALS`): **+65 points** (triggered by `credentials_requested == "yes"` — strictly account passwords, OTPs, net banking logins, access codes, blank cheques; independently triggers High Risk). Standard onboarding personal documents (`personal_documents_requested`) are tracked separately with **0 penalty points** (`sensitive_info_requested` retired).
   * Suspected text fee (`FEE_SUSPECTED_TEXT`): **+35 points** (triggers Potential Concern).
   * Suspected text credential (`SENSITIVE_INFO_TEXT`): **+35 points** (Moderate severity; strictly account security secrets, excludes blank cheques).
   * Weak indicators (**+15 points** each, Weak severity): `RECRUITER_PUBLIC_WEBMAIL` (`INDEPENDENTLY_VERIFIED`, provider classification only), `HIGH_PRESSURE_URGENCY` (coercive urgency), `UNREALISTIC_STIPEND` (guaranteed earnings for minimal work).
   * Corporate domain mismatch (`DOMAIN_MISMATCH`): **+20 points** (Moderate severity, `DERIVED_FROM_SUBMITTED_INPUT`).
4. **Standardized 5-Value Finding Status Taxonomy:**
   * `USER_REPORTED`: Explicit structured form selection by student (self-reported, not verified fact).
   * `DETECTED_IN_TEXT`: Regex / keyword pattern matched inside offer text.
   * `INDEPENDENTLY_VERIFIED`: Factual lookup against curated reference dataset or provider list.
   * `UNABLE_TO_ASSESS`: Insufficient information or omitted field (assigned exclusively to inconclusive or omitted checks inside `unverified_checks` or pillar status cards; never emitted in `warning_indicators`).
   * `DERIVED_FROM_SUBMITTED_INPUT`: Finding calculated by comparing submitted information (e.g., domain mismatch).
5. **Standardized 8-Field Warning Indicator Schema & Separation of Warnings:**
   * `warning_indicators`: contains **ONLY actual triggered findings with positive score contributions** (> 0 points). Missing or unavailable checks are structured in `unverified_checks`.
   * Schema: `code`, `name`, `severity`, `score_contribution`, `finding_status`, `supporting_evidence`, `explanation` (measured), `check_availability` (`AVAILABLE`).
6. **Precedence, De-duplication & Verification Finding Architecture:**
   * Verification ingestion: Safely accepts only `DOMAIN_MISMATCH` (+20, Moderate) and `RECRUITER_PUBLIC_WEBMAIL` (+15, Weak); rejects arbitrary score manipulations, overridden severities, incorrect statuses, and unsupported indicator codes.
   * Recruiter Webmail (+15) **suppresses** Corporate Domain Mismatch (+20) to prevent double-penalizing webmail.
   * Event-specific deduplication: Structured fee (+65) suppresses text fee regex (+35) for the same underlying payment event. Structured credentials (+65) suppress text credentials regex (+35).
7. **Decoupled Verification from Risk Scoring:** Reference dataset match does **not** reduce risk scores. Verification gaps contribute **zero risk penalty points**.
8. **Realistic Verification Sources & DNS Deferral:**
   * Company Existence: Curated local reference file `known_companies.json` with field-level source provenance. Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset. Statuses: `LISTED_IN_REFERENCE_DATASET`, `NOT_FOUND_IN_REFERENCE_DATASET`, `UNABLE_TO_DETERMINE`. Matching does not establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.
   * Website Identity: Local hostname syntax validation & domain extraction. Live DNS resolution is deferred to future releases. Does not verify public suffix validity, DNS registration, active hosting, or ownership. Website authenticity permanently labeled `Not Verified`. Zero outbound HTTP or DNS traffic.
   * Recruiter Identity: Email syntax + corporate domain comparison + public webmail classifier. MX-record verification completely removed.
   * Offer Credibility: Deterministic regex and pattern matching.
9. **Measured Explanations:** Explanations avoid universal absolutes and explain risks in measured, evidence-based language.
10. **Scope Exclusion (File Uploads):** `evidence_file` and `multipart/form-data` removed from initial API contract. JSON only.
11. **Stateless Database Deferral:** SQLite table initialization deferred. Prototype executes statelessly in-memory.
12. **Defensive Security & Privacy:** Safe text DOM rendering (`element.textContent`) against XSS; zero network socket calls (SSRF neutralized by design); zero PII in operational logs.
13. **Hermetic Automated Testing:** 25 mandatory scenario test cases executed offline via `pytest` in < 50ms per test.

---

## 5. Current Phase & Status
* **Phase 1 (Requirements & Baseline):** Completed & Approved.
* **Phase 2 (UI/UX Design & Documentation):** Completed & Approved (initial single-screen UI reference).
* **Phase 3 (Backend Architecture & Implementation — Stages 1–5.1):** Completed & Approved (`POST /api/assess`, validator, deterministic risk engine, offline company/domain/recruiter verifiers, unified verification service, API contract audit).
* **Stage 6 & Stage 6 QA (Initial Frontend & Credential Question Fix):** Implemented & Completed (`GET /`, semantic HTML5/CSS/Vanilla JS interface, `credentials_requested` prompt/helper aligned cleanly to Stage 3.1 by excluding blank cheques). Live Chrome visual verification remains incomplete due to host Chrome DevTools unavailability.
* **Stage 6.1 (Guided Assessment Redesign):** **Approved; not implemented** (active interaction spec captured in `docs/phase-6/guided-assessment-redesign.md`).

### Approved Stage 6.1 Frontend Direction & Frozen Backend Contract
1. **Three-Step Guided Form + Dedicated Result Screen:**
   * **Step 1 (`Company & Recruiter Info`):** `company_name`, `company_website`, `recruiter_name`, `recruiter_email`.
   * **Step 2 (`Internship & Payment Details`):** `internship_role`, `duration`, `stipend`, `offer_text`, `payment_requested` (`yes`/`no`, no default), conditional `payment_amount`, `payment_purpose`, optional `payment_purpose_details` (revealed only on `yes`, cleared and excluded on `no`), `credentials_requested`, and `personal_documents_requested`.
   * **Step 3 (`Review & Generate Assessment`):** Readable summary of collected inputs with Back/Continue navigation and final submit action.
   * **Dedicated Result Screen:** Replaces the result box appended below the long form; displays prominent risk score, restrained tier colors, clear separate warning cards with evidence, all 4 `verification_pillars`, separated `unverified_checks`, optional `suppressed_indicators`, `recommendations`, and Print/Reset actions.
2. **In-Memory State & Zero Client Persistence:** Answers persist across Back/Continue step transitions strictly in JavaScript memory (no `localStorage`, `sessionStorage`, cookies, or database writes).
3. **Strictly Frozen Backend Contract:** Stage 6.1 makes **zero changes** to Flask API routes (`POST /api/assess`), request/response field names, validator rules, risk-engine weights, heuristics, deduplication, thresholds, finding statuses, or offline verifiers.

---

## 6. Strict Development Restrictions & Instructions
* **No Speculative Dependencies:** Do not add libraries or packages without verified necessity and user approval.
* **Honor Active Phase Boundaries:** Keep frontend redesign isolated from backend logic and enforce Stage 6.1 approval boundaries before writing redesign code.
* **No Feature Scope Creep:** Reject requests to add user accounts, login screens, dashboards, scan history, or administrative queues.
* **Maintain Documentation Integrity:** Keep all reference files synchronized with approved architecture and scope without silently overwriting historical Phase 2 records.

---
*End of Document `docs/MEMORY.md`*
