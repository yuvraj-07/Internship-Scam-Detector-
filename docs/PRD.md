# Product Requirements Document (PRD)
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-REF-PRD`  
**Document Status:** Reconciled Specification — Awaiting Implementation Approval  
**Version:** 1.3.1  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Project Purpose & Problem Statement

### 1.1 Context
University students and early-career job seekers are frequently targeted by fraudulent recruitment schemes, deceptive internship postings, and predatory training consultancies. Fraudulent actors exploit students' urgency to secure mandatory academic internship credits, build resumes, or earn income. Common deception patterns include impersonating recognized corporate brands, issuing unverified offer letters, demanding upfront "training," "laptop deposit," or "registration" fees, and harvesting sensitive identity credentials.

### 1.2 Core Mission
The **Internship Scam Detector** is a specialized, web-based utility designed to analyze submitted internship offers and provide students with an immediate, explainable, and objective assessment of identifiable scam indicators.

### 1.3 Core Product Principle
> **"One page. One purpose. One clear result."**

The tool functions strictly as a focused screening utility. It eliminates friction by removing user accounts, avoiding multi-page flows, and delivering structured, actionable evaluation directly on a single page.

---

## 2. Target Users & Stakeholders

* **Primary Users:** University students (undergraduate and postgraduate) and recent graduates actively evaluating internship offers or recruitment messages.
* **Potential Future Stakeholders (Non-Users in Prototype):** University placement cells and academic advisors may be consulted as future stakeholders, but are **not** direct users, administrators, or account holders for this prototype.

---

## 3. Approved Prototype Scope

The prototype scope is strictly limited to the following capabilities:

1. **Single-Page Verification Interface:** A unified, vertical page containing the minimal header, introduction, verification form, submission action, dynamic assessment result, and minimal footer.
2. **Company Information Form:** Inputs for Company Name (required), Company Website (optional), Recruiter Name (optional), and Recruiter Email (optional).
3. **Internship Offer Form:** Inputs for Internship Role (required), Internship Duration (`duration`, optional), Stipend Details (`stipend`, optional), and Offer Text / Job Description (`offer_text`, required, minimum 30 trimmed characters).
4. **Payment & Suspicious Request Inquiries:** Structured queries determining whether payments (`payment_requested`: `Yes` or `No`), account credentials (`credentials_requested`: `Yes`, `No`, or `Not sure`), or personal documents (`personal_documents_requested`: `Yes`, `No`, or `Not sure`) are being solicited, utilizing progressive disclosure (payment amount, payment purpose category, and optional explanation details appear only if the user explicitly selects "Yes" for payment demand).
5. **Text-First Processing (File Uploads Deferred):** The initial working prototype evaluates structured form inputs and pasted offer text via JSON. Supporting file uploads and document parsing are deferred from the initial scope.
6. **Explainable Risk Assessment:** A 0–100 additive heuristic Risk Score classified into three approved categories (Low Concern: 0–25, Potential Concern: 26–60, High Risk: 61–100).
7. **4 Decoupled Verification Pillars:** Distinct, decoupled verification statuses for:
   * Company Existence (`LISTED_IN_REFERENCE_DATASET`, `NOT_FOUND_IN_REFERENCE_DATASET`, `UNABLE_TO_DETERMINE`)
   * Website & Domain Identity (Hostname syntax validation & domain extraction; authenticity permanently `Not Verified`)
   * Recruiter Identity (Domain comparison & webmail classification; MX checks removed; webmail suppresses corporate mismatch)
   * Internship Offer Credibility (Deterministic regex & pattern heuristics; narrowed credential scope)
8. **Identified Warning Indicators:** Specific red flags conforming to the 8-field schema with measured rationales, supporting evidence snippets, and standardized finding statuses. `warning_indicators` contains **only findings with positive score contributions**.
9. **Transparency of Inconclusive Checks (`unverified_checks`):** Structured disclosure of checks that could not be completed due to missing input or tool boundaries.
10. **Actionable Precaution Checklist:** Step-by-step guidance directing the student on concrete due-diligence steps to take before proceeding.
11. **Printable / Downloadable Assessment Report:** Clean, print-ready layout formatted via standard print stylesheets (`@media print`).

---

## 4. Explicit Exclusions (Out of Scope)

To preserve utility focus and prevent scope creep, the following are strictly excluded:
* **No Authentication / Registration:** No user accounts, student logins, passwords, email verification, or session tokens.
* **No Admin Roles or Management:** No administrative accounts, admin login, user management, or role-based access control.
* **No Dashboards or Sidebars:** No student dashboard, admin dashboard, analytics widgets, or sidebar navigation.
* **No Scan History or Saved Searches:** No user-facing history or stored past scans.
* **No Admin Review Queues:** No manual moderation panel, review queue, or ticket triage workflow.
* **No Audit Log Interface:** No user-facing or admin-facing log inspection views.
* **No Marketing or Promotional Content:** No marketing landers, testimonials, promotional blurbs, pricing cards, or decorative hero graphics.
* **No Multi-Page Navigation:** No routing between multiple views or pages.
* **No File Uploads in Initial Scope:** Initial API is strictly JSON without multipart handling.
* **No Live DNS Queries, External PSL Lookups, or Web Crawling:** Zero outbound socket lookups in initial prototype.

---

## 5. Privacy, Data Handling & Classification

Data handling is governed by three distinct categories:

### Category A: Data Collected (User Submissions)
The application collects information explicitly submitted by the user through the form:
* Company Name, Company Website, Recruiter Name, Recruiter Email.
* Internship Role, Internship Duration, Stipend Details, Offer Description / Text.
* Explicit user answers to payment solicitation and sensitive credential requests.

*Strict Rule:* The application must never solicit unnecessary student personal data, such as student national identity numbers (Aadhaar, SSN, PAN), bank passwords, debit/credit card details, or personal login credentials.

### Category B: Data Temporarily Processed
* Submitted text, domain identifiers, and questionnaire responses are processed transiently in application memory during the assessment request lifecycle.
* Once the JSON response is delivered, the in-memory request context is garbage-collected.

### Category C: Data Persistently Stored
* **No Complete Submissions Stored:** The application does not permanently store complete internship offers or full pasted offer text.
* **No Recruiter Contact Retention:** Recruiter email addresses and names must not be permanently retained in application databases.
* **Database Initialization Deferred:** Database persistence for assessment transactions is **formally deferred**. The prototype executes completely statelessly in-memory.

---

## 6. Functional & Non-Functional Requirements

### 6.1 Functional Requirements
* **FR-1 (Validation):** Form must validate required inputs on both client and server before analysis.
* **FR-2 (Neutral Selection Defaults):** Radio questions for payment and sensitive information requests must **not** have preselected default answers; explicit selection is required (`Yes` or `No` for payment demand; `Yes`, `No`, or `Not sure` for sensitive credential/personal document requests).
* **FR-3 (Progressive Disclosure):** Payment amount, payment purpose category, and optional payment explanation details are hidden by default and only display when the user selects `Yes` for payment solicitation.
* **FR-4 (Additive Heuristic Evaluation):** Offer text must be scanned for identifiable scam indicators using an additive scoring model starting at 0 and capped at 100.
* **FR-5 (Decoupled Verification):** Recruiter email domain, website domain, and company existence must be cross-referenced independently without conflating company existence with offer authenticity. Real company existence must never reduce risk scores.
* **FR-6 (Single-Page Dynamic Display):** Assessment results must render dynamically below the form without triggering a page reload.
* **FR-7 (Form Reset):** A clear reset action must restore all fields to their empty/unselected initial state and hide the results container.

### 6.2 Non-Functional Requirements
* **NFR-1 (Performance):** Heuristic assessment response must complete within 50ms locally due to hermetic, in-memory execution.
* **NFR-2 (Accessibility):** The interface must achieve WCAG 2.1 Level AA compliance (minimum 4.5:1 text contrast, visible focus rings, full keyboard accessibility, touch targets $\ge 44\times 44\text{px}$).
* **NFR-3 (Responsiveness):** Fluid layout across Desktop ($\ge 1024\text{px}$), Tablet ($768\text{px}-1023\text{px}$), and Mobile ($< 768\text{px}$) viewports with zero horizontal overflow.
* **NFR-4 (Explainability):** Every risk score must be accompanied by measured, plain-language explanations of triggered indicators, standardized finding statuses, and evidence snippets.

---

## 7. Assumptions & Critical Limitations

1. **Heuristic Risk Index vs. Mathematical Probability:** The 0–100 score is a heuristic risk indicator reflecting detected warning signs and verification gaps. It does **not** represent a mathematical probability of fraud.
2. **The Score of 0 Meaning:** A score of 0 indicates that no defined indicators were triggered; it does **not** guarantee legitimacy or safety.
3. **The Reference Dataset Caveat:** The company verifier determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset (`known_companies.json`). A match does not establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.
4. **Weak Indicator Status for Free Webmail:** A recruiter utilizing a free webmail service (`@gmail.com`, `@yahoo.com`) is a weak warning indicator (+15 pts) and must **never** independently establish fraud.
5. **Honest Limitations:** Unverified checks must be explicitly presented in `unverified_checks`, and must never be treated as affirmative proof of fraud.

---
*End of Document `docs/PRD.md`*
