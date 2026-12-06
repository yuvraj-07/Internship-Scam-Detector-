# Phase 2 — UI/UX Specification: Internship Scam Detector
**Document ID:** `DOC-P2-001`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Product Vision & UX Philosophy

### 1.1 Core Mission
The **Internship Scam Detector** is a specialized, web-based utility designed to protect undergraduate and postgraduate students from fraudulent employment offers, deceptive recruitment practices, and financial exploitation during their internship search.

Unlike conventional career platforms, applicant tracking systems, or multi-tenant SaaS dashboards, this tool operates strictly as a **focused, privacy-conscious screening utility**.

### 1.2 The Guiding Design Principle
> **"One page. One purpose. One clear result."**

A first-time student user who has received an unsolicited offer letter, suspicious email, or WhatsApp message must be able to understand the utility immediately, input the available details within 60 to 90 seconds, and receive an objective, explainable risk assessment without reading instructions, creating accounts, or navigating multiple pages.

### 1.3 Key UX Tenets
1. **Zero Barrier to Entry:** No user accounts, passwords, email verification, or registration barriers. Immediate access to the utility upon landing.
2. **Neutral Choice Defaults:** The interface avoids preselecting answers for risk-critical questions (e.g., payment demands). It requires conscious, explicit student selections (`Yes`, `No`, `Not sure`).
3. **Progressive Disclosure:** Minimize cognitive overload by presenting primary fields initially, dynamically unveiling secondary conditional questions (e.g., payment amount and purpose) only when relevant.
4. **Transparent & Explainable Risk:** Never present an opaque "black-box" risk number without decomposing it into concrete, understandable factors (company existence, domain legitimacy, recruiter email verification, offer text red flags).
5. **Honest Uncertainty & Nuance:** Missing records or third-party service downtime are explicitly distinguished from affirmative fraud (`Unable to check` / `Not verified`). Legitimate company existence is never conflated with recruiter legitimacy (addressing company impersonation risk). A recruiter using a free webmail service (`@gmail.com`) is treated as a weak indicator and never independently establishes fraud.
6. **Actionable Guidance:** Every assessment output transitions immediately into clear, prioritized precautionary recommendations tailored to the specific risk signals detected.
7. **Structured Privacy & Data Governance:** 
   * *Data Collected (Category A):* Information explicitly submitted by the user. Unnecessary personal data (Aadhaar, PAN, SSN, bank passwords, OTPs) is strictly rejected.
   * *Data Temporarily Processed (Category B):* Transient in-memory evaluation during request processing.
   * *Data Persistently Stored (Category C):* No complete submissions, full offer texts, recruiter contact info, or uploaded evidence files are retained permanently. Database logging is provisional and pending approval.

---

## 2. Target Audience & Stakeholder Roles

### 2.1 Primary User Persona
* **Demographic:** University students (undergraduate and postgraduate), recent graduates, vocational trainees seeking internships.
* **Context of Use:** Under pressure to secure academic credits, build resumes, or gain income; vulnerable to high-pressure recruitment tactics (e.g., "Pay Rs 2,500 for training before onboarding", "Immediate selection without interview").
* **Technical Savvy:** General digital literacy (browsing, email, messaging apps), but limited experience with corporate domain verification, WHOIS records, or employment contracts.
* **Emotional State:** Anxiety (fear of missing an opportunity vs. fear of being scammed).

### 2.2 Potential Future Stakeholders (Non-Users in Prototype)
* **Campus Placement Cells & Mentors:** Placement advisors may serve as external reference stakeholders or advisory recipients of printed reports, but are **not** direct users, administrators, or account holders in this prototype.

---

## 3. High-Level Page Structure

The entire user journey takes place on **one single, responsive webpage** organized vertically into six logical sections:

```
+─────────────────────────────────────────────────────────────────────────────+
| A. Minimal Header: Project Wordmark & Academic Prototype Pill Badge         |
+─────────────────────────────────────────────────────────────────────────────+
| B. Short Introduction: "Check an internship before you apply"               |
+─────────────────────────────────────────────────────────────────────────────+
| C. Internship Verification Form (Four Grouped Cards)                        |
|    - Group 1: Company Details (Name*, Website, Recruiter Name, Email)       |
|    - Group 2: Internship Details (Role*, Duration, Stipend, Offer Text*)    |
|    - Group 3: Payment & Suspicious Requests (Yes / No / Not sure)           |
|               (No preselected defaults; progressive disclosure on Yes)      |
|    - Group 4: Optional Supporting Evidence Upload (PDF/Image <= 5MB)        |
+─────────────────────────────────────────────────────────────────────────────+
| D. Primary Action Area:                                                     |
|    - CTA Button ("Check internship credibility")                            |
|    - Clear Form Action Link                                                 |
|    - Accessible Loading Spinner & Status Copy                               |
+─────────────────────────────────────────────────────────────────────────────+
| E. Assessment Result (Renders dynamically below form post-submit)           |
|    - 0–100 Risk Score & Category Banner (Provisional 3-Tier Classification) |
|    - Executive Summary & Company Impersonation Notice                       |
|    - 4 Decoupled Verification Pillars (Company, Website, Recruiter, Offer)  |
|    - Identified Warning Indicators (with trigger, evidence, and rationale)  |
|    - Inconclusive / Unverified Checks Box                                   |
|    - Actionable Precaution Checklist (4 prioritized student steps)          |
|    - Utilities: Print / Save Report | Assess Another Offer                  |
+─────────────────────────────────────────────────────────────────────────────+
| F. Minimal Footer: Educational Disclaimer & Attribution                     |
+─────────────────────────────────────────────────────────────────────────────+
```

---

## 4. Section-by-Section Functional & UX Requirements

### Section A — Minimal Header
* **Wordmark:** "Internship Scam Detector" in bold, legible typography paired with a subtle shield icon.
* **Context Pill:** "Academic Prototype" tag.
* **Strict Constraint:** No navigation links, user avatars, hamburger menus, or external promotional links.

### Section B — Short Introduction
* **Primary Heading (H1):** "Check an internship before you apply."
* **Supporting Subtitle:** "Enter the company and offer details to identify potential warning signs and understand what could be verified."
* **Data Transparency Note:** "We do not ask for or store your personal passwords, banking credentials, or government identity documents."

### Section C — Internship Verification Form
Organized into four visually distinct card groups:

#### Group 1: Company Details
* **Company Name (Required):** Official trading or legal name stated in the offer.
* **Company Website (Optional):** URL provided in communication.
* **Recruiter Name (Optional):** Sender or hiring contact.
* **Recruiter Email (Optional):** Sender email address. Free email domains (`@gmail.com`) are treated as a weak indicator, never as independent proof of fraud.

#### Group 2: Internship Details
* **Internship Role / Title (Required):** Job title (e.g., "Software Engineering Intern").
* **Internship Description or Offer Text (Required):** Multi-line textarea for pasted email/message text (minimum 30 characters).
* **Stipend Information (Optional):** Fixed, variable, performance-linked, or unpaid terms.
* **Internship Duration (Optional):** Tenure selection (e.g., "3 Months", "6 Months", "Flexible").

#### Group 3: Payment & Suspicious Requests (Progressive Disclosure)
* **Payment Solicitation Question (Required):** Segmented choice: **Yes / No / Not sure** (**No default preselection**; user must explicitly select).
* **Conditional Sub-fields (revealed only if `Yes`):**
  * Payment Amount: Stated currency value.
  * Payment Purpose: Defined categories ("Training / Course Fee", "Laptop / Hardware Deposit", "Registration Fee", "Certification Fee", "Other").
* **Sensitive Information Question (Required):** Segmented choice: **Yes / No / Not sure** (**No default preselection**; e.g., asking for bank OTPs, passwords, blank cheques, original certificates).

#### Group 4: Supporting Evidence (Optional)
* **Offer Letter / Screenshot Upload:** Optional file upload (PDF, PNG, JPG, WEBP $\le 5\text{MB}$).
* *Text-First Principle:* Form explicitly clarifies that the core assessment functions fully using pasted text alone. Document upload is optional and secondary.

### Section D — Submit Action & Feedback Area
* **Primary CTA Button:** Centered high-contrast button: **"Check internship credibility"**.
* **Reset Link:** "Clear form" text button.
* **Loading State:** Button disables, prevents double-clicks, and shows an accessible spinner with status text: *"Analyzing offer credibility and checking verification signals..."*
* **Validation Errors:** High-visibility inline red error text below invalid fields; keyboard focus shifts to the first error.

### Section E — Assessment Result Section
Renders dynamically below the form post-submission:
1. **0–100 Risk Score & Banner:** Provisional 3-tier classification:
   * `Low Concern • Likely Credible` (0–25, Green)
   * `Potential Concern • Proceed with Caution` (26–60, Amber)
   * `High Risk • Significant Scam Indicators` (61–100, Red)
   * The score is a heuristic risk indicator, **not** a mathematical fraud probability.
2. **Executive Summary Statement:** Contextual narrative with explicit **Company Impersonation Caveat**.
3. **4 Decoupled Verification Pillars:**
   * *Company Existence:* Verified / Not Verified / Unable to Check.
   * *Website Identity:* Verified / Potential Concern / Not Verified / Unable to Check.
   * *Recruiter Identity:* Verified / Potential Concern / Not Verified / Unable to Check.
   * *Offer Credibility:* No Warning Found / Potential Concern / Critical Red Flag.
4. **Categorized Warning Indicators:** Each indicator displays trigger, supporting evidence snippet, educational explanation, finding status (verified/suspected/unverified), and check availability. Overlapping duplicate indicators are consolidated.
5. **Inconclusive & Unverified Checks:** Explicit disclosure of uncompleted checks (e.g., website omitted, DNS timeout).
6. **Actionable Precaution Checklist:** 4 prioritized steps for student safety.
7. **Report Utilities:** "Print / Save PDF Report" and "Assess Another Offer".

### Section F — Minimal Footer
* Educational project attribution and academic disclaimer.

---

## 5. Scope Boundaries & Intentional Exclusions

To preserve prototype focus and usability, the following capabilities are **strictly excluded**:
* No user accounts, registration, login, or student passwords.
* No student dashboard, admin dashboard, or sidebar navigation.
* No scan history or user tracking.
* No admin review queues, moderation tickets, or user management.
* No audit log inspection interfaces.
* No marketing landing pages, testimonials, promotional blurbs, or hero animations.
* No multi-page routing.

---
*End of Document `docs/phase-2/ui-ux-specification.md`*
