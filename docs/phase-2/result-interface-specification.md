# Phase 2 — Result Interface Specification: Internship Scam Detector
**Document ID:** `DOC-P2-004`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Principles of Explainable Risk & Honest Uncertainty

The assessment result must provide a calm, objective, educational evaluation of the submitted offer. It must never act as an alarmist "black box" that issues arbitrary verdicts.

### Core Assessment Axioms:
1. **Heuristic Risk Index (Not Mathematical Probability):** A score of 75/100 does **not** mean "a 75% mathematical probability that this offer is a scam." It represents a **heuristic risk index** indicating that significant scam indicators or verification anomalies were identified during screening.
2. **The Impersonation Caveat:** The existence of a real, registered company **does not prove** that the recruiter or offer is genuine. Real companies are frequently impersonated. Real company existence must **never automatically reduce or override** risk scores when suspicious indicators are detected.
3. **Weak Indicator Status for Free Webmail:** A recruiter using a free webmail service (`@gmail.com`, `@yahoo.com`) is a **weak warning indicator** and must **never independently establish fraud** (many legitimate early-stage startups and small businesses use webmail).
4. **Honest Uncertainty & Service Downtime:** An unverified registry lookup, missing domain, or third-party service timeout must **never** be labeled as proof of fraud. It must be explicitly labeled as **"Unable to check"** or **"Not verified"**.
5. **Decoupled Verification vs. Scoring:** Verification statuses (whether an entity or domain exists) are displayed separately from heuristic risk indicators (behavioral red flags like upfront fees).

---

## 2. Risk Score & Category Taxonomy

### 2.1 The 0–100 Risk Index
The overall credibility is communicated via a numerical **Risk Score (0–100)**:
* **Higher Score = Higher Risk of Exploitation / Fraud**
* **Lower Score = Lower Concern / Stronger Credibility Indicators**

```
 0                    25                    60                   100
[────── LOW RISK ──────│──── MODERATE RISK ───│──── HIGH RISK ────]
  Likely Credible        Proceed with Caution   Critical Red Flags
  #16865B                #D99A25                #C93B2B
```

### 2.2 Provisional 3-Tier Category Definitions

> [!NOTE]
> All score thresholds below are **provisional, unvalidated heuristic boundaries** established for prototype testing and evaluation.

#### Category A: Low Concern / Likely Credible (Score: 0 – 25)
* **Badge Text:** `Low Concern • Likely Credible`
* **Color Palette:** Success Green (`#16865B`), Background Light Tint (`#E8F5EE`), Border (`#A3D9BE`).
* **Tone:** Reassuring, yet prudently advises routine due diligence before signing.
* **Standard Narrative:** *"Our automated screening did not detect major fraud indicators. Continue with standard interview and verification practices before accepting or signing."*

#### Category B: Potential Concern / Proceed with Caution (Score: 26 – 60)
* **Badge Text:** `Potential Concern • Proceed with Caution`
* **Color Palette:** Warning Amber (`#D99A25`), Background Light Tint (`#FEF7E6`), Border (`#F6D087`).
* **Tone:** Alerting, inquisitive, and cautionary.
* **Standard Narrative:** *"Several inconsistencies or unverified elements were identified (e.g., mismatch between recruiter domain and corporate brand, vague offer terms). We recommend verifying the recruiter's identity through official corporate channels before proceeding."*

#### Category C: High Risk / Significant Scam Indicators (Score: 61 – 100)
* **Badge Text:** `High Risk • Significant Scam Indicators`
* **Color Palette:** Danger Red (`#C93B2B`), Background Light Tint (`#FDF0EE`), Border (`#F5B8B1`).
* **Tone:** Direct, urgent, and protective without being hyperbolic.
* **Standard Narrative:** *"This offer displays critical red flags commonly found in fraudulent recruitment schemes, such as upfront payment demands or credential harvesting. Do NOT transfer funds or provide sensitive documents."*

---

## 3. The 4 Decoupled Verification Pillars

To ensure transparency, the assessment displays four dedicated verification status cards side-by-side (2x2 grid on desktop, stacked on mobile):

### Pillar 1: Company Existence
* **Scope:** Did the provided company name match established corporate or public entity registries?
* **Allowed Status Labels:**
  * `Verified Information` — Entity found in corporate registry or recognized reference database.
  * `Not Verified` — Name could not be matched against active corporate registries.
  * `Unable to Check` — Registry service temporarily unavailable or insufficient search data provided.
* **Impersonation Subtext:** *"Note: Company existence does not guarantee the recruiter truly represents this organization."*

### Pillar 2: Website & Domain Identity
* **Scope:** Is the provided website domain active, properly formatted, established, and secured?
* **Allowed Status Labels:**
  * `Verified Information` — Domain is active, established, and utilizes valid HTTPS.
  * `Potential Concern` — Domain is newly registered (< 30 days old), uses unusual TLDs, or is inactive.
  * `Not Verified` — No website provided by the user.
  * `Unable to Check` — DNS query timed out or domain resolution failed.

### Pillar 3: Recruiter Identity
* **Scope:** Is the recruiter utilizing an authenticated corporate email domain versus a free/disposable webmail provider?
* **Allowed Status Labels:**
  * `Verified Information` — Recruiter email matches the authenticated corporate website domain.
  * `Potential Concern` — Recruiter uses free public webmail (e.g., Gmail, Yahoo, Outlook) or mismatched domain (weak warning indicator).
  * `Not Verified` — No recruiter email provided for verification.
  * `Unable to Check` — Mail exchanger (MX) verification unavailable.

### Pillar 4: Offer Credibility & Text Analysis
* **Scope:** Does the textual content contain linguistic patterns characteristic of recruitment scams?
* **Allowed Status Labels:**
  * `No Warning Found` — Standard professional employment vocabulary and reasonable terms.
  * `Potential Concern` — Vague job responsibilities, urgent deadlines, or absence of interview milestones.
  * `Critical Red Flag` — Mandatory upfront fee request, equipment deposit, or sensitive credential demand.

---

## 4. Warning Indicators Presentation & Structured Schema

When suspicious signals are identified, they are rendered in a dedicated **Warning Indicators & Evidence** card.

### 4.1 The 5-Attribute Warning Indicator Schema
To maintain rigor and avoid duplicate counting, every emitted indicator must document:
1. **Trigger Condition:** The specific red flag identified (e.g., `UPFRONT_FEE_SOLICITATION`).
2. **Supporting Input / Evidence:** The exact input field value or text excerpt that triggered the flag.
3. **Rationale ("Why it matters"):** Plain-language explanation of why this pattern is associated with recruitment exploitation.
4. **Finding Status:** `Verified` (confirmed factual discrepancy/input), `Suspected` (heuristic keyword pattern match), or `Unverified`.
5. **Check Availability:** `Available`, `Unavailable`, or `Inconclusive`.

*Double-Counting Rule:* The engine must never emit multiple duplicate indicators that describe the same underlying event (e.g., if a payment demand is captured via the form choice, do not count the same payment snippet a second time from the offer text).

### 4.2 Standard Warning Indicators Library
1. **Advance Fee Solicitation (`FEE_DETECTED`):**
   * *Severity:* Critical Red Flag
   * *Finding Status:* Verified (explicit input)
   * *Explanation:* Legitimate employers pay interns; they do not require candidates to pay for training, software access, background checks, or laptop deposits.
2. **Public Webmail Domain (`FREE_WEBMAIL`):**
   * *Severity:* Weak Warning Indicator / Potential Concern
   * *Finding Status:* Verified (email syntax check)
   * *Explanation:* Corporate recruiters typically contact candidates via domain-authenticated email. While common for freelancers and small teams, public webmail requires extra verification. **(Not proof of fraud on its own).**
3. **Sensitive Credential Demands (`CREDENTIAL_HARVESTING`):**
   * *Severity:* Critical Red Flag
   * *Finding Status:* Verified (explicit input)
   * *Explanation:* Asking for net banking passwords, Aadhaar OTPs, debit card numbers, or blank signed cheques is a severe fraud indicator.
4. **Immediate Selection Without Evaluation (`NO_INTERVIEW`):**
   * *Severity:* Potential Concern
   * *Finding Status:* Suspected (text pattern heuristic)
   * *Explanation:* Instant offers extended without any phone, video, or technical assessment often signal indiscriminate mass-solicitation scams.
5. **Urgency & Pressure Tactics (`HIGH_PRESSURE_TACTIC`):**
   * *Severity:* Potential Concern
   * *Finding Status:* Suspected (text pattern heuristic)
   * *Explanation:* Demands to accept an offer within hours or risk losing the role are designed to bypass rational scrutiny.

---

## 5. Inconclusive & Unverified Checks Section

Transparency requires acknowledging what the system **could not verify**:
* **Header:** `Checks That Could Not Be Completed`
* **Explanatory Subtitle:** *"The following checks could not be decisively verified based on the submitted details. Incomplete checks do not indicate fraud, but require independent verification."*
* **Dynamic Items:**
  * If no website was entered: *"Company website was not provided. Domain age and SSL security could not be checked."*
  * If no recruiter email was entered: *"Recruiter email was not provided. Corporate domain affiliation could not be checked."*
  * If physical address was omitted: *"Physical office premises could not be validated against business directory maps."*

---

## 6. Actionable Precaution Checklist

The result ends with a prioritized, concrete action plan for the student:
1. **Do NOT send money under any pretext.** Genuine internships never charge application, training, or deposit fees. Any request for money is an immediate reason to pause.
2. **Cross-check through official corporate channels.** Locate the company's official website independently via search engines. Find their HR or careers contact and ask if this offer is genuine.
3. **Verify the recruiter on LinkedIn.** Search for the recruiter's name and confirm they are actively listed as an employee of the stated company.
4. **Discuss the offer with your college placement cell or faculty mentor.** Share the offer details before signing or sharing any identity documents.

---

## 7. Printable & Downloadable Report Specification

The user is provided with a **"Print / Save PDF Report"** button:
* Formatted via standard `@media print` CSS.
* Suppresses the interactive form, submit buttons, and header wordmarks.
* Displays a clean summary header (Title, Date/Time stamp, Company, Role).
* Renders the 0–100 Risk Score, 4 Verification Pillars, Warning Indicators, and Checklist with high-contrast grayscale styling.
* Includes the academic disclaimer in a distinct footer box.

---
*End of Document `docs/phase-2/result-interface-specification.md`*
