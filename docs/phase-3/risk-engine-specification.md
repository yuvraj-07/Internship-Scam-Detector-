# Phase 3 — Risk Assessment Engine Specification
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-003`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Rule-Based Scoring Engine & Heuristics  

---

## 1. Engine Philosophy & Core Tenets

The Risk Assessment Engine is a **deterministic, rule-based screening engine**. It evaluates candidate internship offers and computes an explainable heuristic **Risk Score (0–100)**.

### Core Engine Tenets:
1. **Explainable Additive Logic:** The score starts at $0$ and accumulates points strictly when evidence-backed suspicious indicators are triggered. It is capped at $100$.
2. **Heuristic Severity Index (Not Probability):** The score represents a **heuristic risk index**. It must **never** be described as a mathematical probability of fraud or a statistically validated probability. A score of 65 reflects the presence of a critical fraud indicator, not a 65% statistical chance of crime.
3. **Score of 0 Limitation:** A score of $0$ indicates only that *no defined scam indicators were detected* in the submitted input. It does **not** guarantee legitimacy, legality, or genuine employer authenticity. This limitation must be explicitly disclosed in results.
4. **Impersonation Protection (No Score Reductions for Reference Listing):** Real companies are frequently impersonated. Therefore, a match in the local reference dataset **never reduces or discounts** the risk score when suspicious behavioral indicators (e.g., payment demands) are present.
5. **Honest Uncertainty & Separation of Unverified Checks:** Missing optional inputs, unknown companies, and unverified checks contribute **zero automatic risk penalty**. Missing or unavailable checks are **never** emitted as scored warning indicators; they are structured cleanly in `unverified_checks`.
6. **Measured, Evidence-Based Explanations:** Explanations avoid universal absolutes (such as "legitimate employers never charge money") and instead explain that conditioning an appointment, job offer, or completion certificate on mandatory candidate fees is a serious warning sign commonly associated with recruitment scams.
7. **Decoupled Architecture:** Verification status cards (Pillars 1–4) are computed and displayed independently from behavioral risk indicators.

---

## 2. Approved Risk Categories (Preserved from Phase 2)

The 3-tier categorization approved in Phase 2 remains strictly unchanged:

```
[ Score: 0 ───────────────── 25 ───────────────── 60 ──────────────── 100 ]
     │                         │                         │
     ▼                         ▼                         ▼
 Category A:               Category B:               Category C:
 Low Concern               Potential Concern         High Risk
 Likely Credible           Proceed with Caution      Significant Scam Indicators
 (Green #16865B)           (Amber #D99A25)           (Danger Red #C93B2B)
```

* **Score 0–25 (`Low Concern / Likely Credible`):** No critical red flags identified. Routine caution advised. (Note: does not guarantee safety).
* **Score 26–60 (`Potential Concern / Proceed with Caution`):** Moderate anomalies or suspected text patterns identified (e.g., unconfirmed fee phrasing in text, corporate domain mismatch). Independent verification required before proceeding.
* **Score 61–100 (`High Risk / Significant Scam Indicators`):** Critical scam indicators confirmed (e.g., explicit payment demands as a condition of hiring or sensitive credential harvesting). Immediate warning issued.

---

## 3. Standardized Finding Status Taxonomy

All findings and emitted indicators use a standardized 4-value finding taxonomy:

* **`USER_REPORTED`**: Sourced directly from explicit structured questionnaire selections made by the student (e.g., radio buttons, dropdown choices).  
  > [!IMPORTANT]
  > Structured answers are self-reported by the student, NOT independently verified facts. The engine evaluates what the student reported while maintaining clear attribution.
* **`DETECTED_IN_TEXT`**: Sourced from automated regex keyword or pattern matching inside the submitted `offer_text`. Treated as a suspected heuristic finding, not an absolute fact.
* **`INDEPENDENTLY_VERIFIED`**: Sourced from factual cross-referencing against a local curated reference dataset or provider list (e.g., company name presence in `known_companies.json` or classifying a recruiter email domain against the curated public-webmail provider list for `RECRUITER_PUBLIC_WEBMAIL`). Never assigned to subjective user selections or regex heuristics. For `RECRUITER_PUBLIC_WEBMAIL`, this verifies **only** the email provider's classification against that reference list; it does **not** independently verify the recruiter's identity, employment, authorization to represent the company, or the authenticity of the internship offer.
* **`UNABLE_TO_ASSESS`**: Assigned exclusively to inconclusive or omitted checks inside `unverified_checks` or pillar status cards. **Never emitted as a scored indicator in `warning_indicators`.**

---

## 4. Indicator Catalog & Scoring Calibration

Every indicator is defined with exact point contributions calibrated against the approved threshold boundaries ($0-25$, $26-60$, $61-100$):

| Indicator Code | Indicator Name | Severity | Points | Trigger Conditions | Required Supporting Evidence | Finding Status | De-duplication Group |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FEE_UPFRONT_DEMAND` | Mandatory Upfront Fee Demand | **Critical** | **+65** | User explicitly selects `payment_requested == "yes"` (confirming money is requested as a condition of getting the internship, starting the internship, or receiving the promised certificate). | Structured choice `yes`, `payment_amount`, `payment_purpose` (context only), and optional `payment_purpose_details`. | `USER_REPORTED` | `FEE_DEMAND` |
| `FEE_SUSPECTED_TEXT` | Fee Demand Mentioned in Text | **Moderate** | **+35** | Regex matches advance payment phrasing (e.g., "training fee", "security deposit", "registration fee") in `offer_text`. | Matched text excerpt from `offer_text`. | `DETECTED_IN_TEXT` | `FEE_DEMAND` |
| `SENSITIVE_CREDENTIALS` | Sensitive Credentials Requested | **Critical** | **+65** | User explicitly selects `credentials_requested == "yes"` for account passwords, OTPs, net banking logins, access codes, or blank cheques. | Structured choice `yes`. | `USER_REPORTED` | `CREDENTIAL_REQUEST` |
| `SENSITIVE_INFO_TEXT` | Sensitive Credentials Mentioned in Text | **Moderate** | **+35** | Regex matches credential theft keywords ("net banking password", "Aadhaar OTP", "debit card pin", "account login password") in `offer_text`. Excludes blank signed cheques and ordinary onboarding documents. | Matched text excerpt from `offer_text`. | `DETECTED_IN_TEXT` | `CREDENTIAL_REQUEST` |
| `DOMAIN_MISMATCH` | Recruiter Email Domain Mismatch | **Moderate** | **+20** | Recruiter corporate email domain does not match submitted company website domain. (Only evaluated when recruiter domain is NOT public webmail). | Extracted domains from `recruiter_email` and `company_website`. | `DERIVED_FROM_SUBMITTED_INPUT` | `RECRUITER_EMAIL_DOMAIN` |
| `RECRUITER_PUBLIC_WEBMAIL`| Public Webmail Recruiter Domain | **Weak** | **+15** | Domain extracted from user-submitted `recruiter_email` matches the local curated public-webmail provider list (`gmail.com`, `yahoo.com`, `outlook.com`, etc.). Verifies provider classification only; does NOT verify recruiter identity, employment, authorization, or offer authenticity. | Normalized domain from `recruiter_email`. | `INDEPENDENTLY_VERIFIED` | `RECRUITER_EMAIL_DOMAIN` |
| `NO_INTERVIEW_OFFER` | Immediate Selection Without Interview | **Moderate** | **+20** | Regex matches direct hire phrases ("selected directly without interview", "no technical round required", "immediate selection letter") in `offer_text`. | Matched text excerpt from `offer_text`. | `DETECTED_IN_TEXT` | `HIRING_PROCESS` |
| `HIGH_PRESSURE_URGENCY` | Coercive Urgency Tactics | **Weak** | **+15** | Regex matches artificial urgency phrases ("offer expires in 2 hours", "immediate response required or seat cancelled") in `offer_text`. | Matched text excerpt from `offer_text`. | `DETECTED_IN_TEXT` | `HIRING_PROCESS` |
| `UNREALISTIC_STIPEND` | Exorbitant Guaranteed Compensation | **Weak** | **+15** | Regex matches guaranteed unrealistic sums with zero qualification prerequisites in `offer_text`. | Matched text excerpt from `offer_text`. | `DETECTED_IN_TEXT` | `COMPENSATION` |

---

## 5. Refined Payment-Demand Interpretation & Scenarios

The engine enforces precise, measured interpretation of payment demands:

### 5.1 Critical Fee Trigger (`FEE_UPFRONT_DEMAND` = +65)
Triggered when the user selects `payment_requested == "yes"`, which explicitly asks: *"Is the recruiter asking you to pay money as a condition of getting the internship, starting the internship, or receiving the promised certificate?"* This encompasses fee categories such as:
1. A registration or processing fee (`registration`).
2. A mandatory training or onboarding fee (`training`).
3. Equipment charges or security deposits (`equipment`).
4. A fee required to receive a completion certificate (`certificate`).
5. An independent paid course required as a condition of the internship (`independent_course`), or another conditional charge (`other`).

The structured `payment_purpose` choice and optional `payment_purpose_details` supply student-reported context for the explanation and evidence fields; they do **not** independently determine or adjust the score. In particular, selecting `other` is not treated as automatically suspicious on its own (`PAYMENT_PURPOSE_UNCLEAR` has been removed from the scoring design).

*Measured Rationale:* A mandatory payment required to obtain an internship, secure selection, begin the role, or receive a promised certificate is a serious warning sign. While some independent educational institutes or certification programs charge tuition separately, genuine corporate internship appointments do not condition employment or certificates on upfront candidate fees.

### 5.2 Optional Purchases or No Payment Demand (No Penalty)
When `payment_requested == "no"` (for example, when a candidate purchases optional personal tools or enrolls in an independent external course not required to obtain the internship, start work, or receive the certificate):
* No payment demand is inferred.
* Score contribution = **0 points** (No penalty; `FEE_SUSPECTED_TEXT` may still evaluate any separate payment phrases detected inside `offer_text`).

---

## 6. Narrowed Scope for Sensitive Credentials

### 6.1 Critical Credential Scope (`SENSITIVE_CREDENTIALS` = +65 & `SENSITIVE_INFO_TEXT` = +35)
To prevent false alarms on standard hiring processes, `SENSITIVE_CREDENTIALS` and `SENSITIVE_INFO_TEXT` apply **strictly** to requests for security secrets and financial access credentials:
* Account login passwords (email, corporate, or university passwords)
* One-Time Passwords (SMS / Email OTPs)
* Net banking passwords, UPI PINs, ATM/debit card PINs
* Direct account access tokens and secrets.

> [!NOTE]
> Blank signed cheques are financial instruments rather than account security credentials; they are excluded from the `SENSITIVE_INFO_TEXT` trigger logic and do not trigger credential theft alerts.

### 6.2 Standard Onboarding Documentation (No Credential Flag)
Ordinary onboarding personal details do **not** trigger `SENSITIVE_CREDENTIALS`:
* Educational transcripts, degree certificates, college identity cards
* Standard resume, work history, and reference contacts
* Standard government identity documents (Aadhaar, PAN, SSN) collected lawfully for employee payroll records.
* *Distinction Mechanism:* The retired combined question (`sensitive_info_requested`) is replaced by two separate required fields: `credentials_requested` (`yes`/`no`/`not_sure`, strictly covering security secrets and banking access that trigger `SENSITIVE_CREDENTIALS` = +65 when `"yes"`) and `personal_documents_requested` (`yes`/`no`/`not_sure`, independently tracking standard onboarding documents with **0 penalty points**). Mention of standard HR onboarding documents in text is likewise categorized as standard documentation with **0 penalty points**.

---

## 7. Recruiter Email & Domain-Mismatch Precedence Rule

1. **`RECRUITER_PUBLIC_WEBMAIL` (+15, Weak Signal, `INDEPENDENTLY_VERIFIED`):**
   * The system extracts the domain from user-submitted `recruiter_email` and classifies it against the local curated public-webmail provider list (`gmail.com`, `yahoo.com`, etc.).
   * `INDEPENDENTLY_VERIFIED` applies **only** to verifying the email provider's classification against that local reference list; it does **not** verify the recruiter's identity, the recruiter's employment, the recruiter's authorization to represent the company, or the authenticity of the internship offer.
   * Free webmail is common among legitimate freelancers, individual founders, and very small early-stage startups. On its own, $+15$ keeps the offer firmly inside **Low Concern** ($15 \le 25$) and does **not** imply fraud, malicious impersonation, or criminal activity.
2. **`DOMAIN_MISMATCH` (+20, Moderate Signal):**
   * Indicates a discrepancy between a submitted corporate website domain (`acmetech.com`) and a recruiter's custom email domain (`hiring@othercorp.com`).
   * On its own, $+20$ keeps the offer inside **Low Concern** ($20 \le 25$).
3. **Precedence & Suppression Rule:**
   * If the recruiter email uses a recognized public webmail service (e.g. `priya@gmail.com`), the engine emits **`RECRUITER_PUBLIC_WEBMAIL` (+15)** and **strictly suppresses `DOMAIN_MISMATCH`**.
   * *Rationale:* A public webmail address by definition does not match a corporate domain. Triggering both would double-penalize the student for the single observation that the recruiter is using Gmail.
   * `DOMAIN_MISMATCH` (+20) is emitted **only** when the recruiter email uses a custom/corporate domain that diverges from the company website.

---

## 8. Event-Specific De-duplication Logic

De-duplication prevents counting the same real-world event twice:

### 8.1 Event-Specific Suppression Principles
1. **Group `FEE_DEMAND`:**  
   * If `FEE_UPFRONT_DEMAND` (+65, USER_REPORTED) is active, it suppresses `FEE_SUSPECTED_TEXT` (+35, DETECTED_IN_TEXT) **only when both refer to the same underlying payment event** (e.g., reported registration fee matching the text fee phrasing).
   * *Prototype Limitation & Conservative De-duplication:* In the prototype, because the input contract provides a single structured payment amount/purpose field and a single unstructured text narrative without itemized multi-transaction parsing, the engine conservatively suppresses overlapping text fee matches that describe the reported fee. If distinct, separate fee events are unambiguously detected (e.g., a reported registration fee plus a separate laptop deposit in text), both can contribute if the input model supports it; otherwise, conservative deduplication prevents artificial score inflation, and itemized multi-event modeling is documented as deferred.
2. **Group `CREDENTIAL_REQUEST`:**  
   * If `SENSITIVE_CREDENTIALS` (+65, USER_REPORTED) is active, it suppresses `SENSITIVE_INFO_TEXT` (+35, DETECTED_IN_TEXT) referring to the same credential solicitation.
3. **Group `RECRUITER_EMAIL_DOMAIN`:**  
   * `RECRUITER_PUBLIC_WEBMAIL` (+15) strictly suppresses `DOMAIN_MISMATCH` (+20).
4. **Group `HIRING_PROCESS`:**  
   * If both `NO_INTERVIEW_OFFER` and `HIGH_PRESSURE_URGENCY` are triggered in the same section of text, select the indicator with the highest score contribution.

---

## 9. Decoupled Verification Statuses (Pillars 1–4)

Verification statuses and risk indicators are strictly decoupled:
* **Pillar 1: Company Existence:**  
  * `LISTED_IN_REFERENCE_DATASET`: Score contribution = **$0$** (Does NOT reduce score).
  * `NOT_FOUND_IN_REFERENCE_DATASET`: Score contribution = **$0$** (Does NOT penalize score).
  * `UNABLE_TO_DETERMINE`: Score contribution = **$0$**.
  * *Dataset Limitations:* Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset. It does not establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.
* **Pillar 2: Website Identity:**  
  * `domain_syntax`: `Valid` | `Invalid` | `Not Provided`.
  * `domain_relationship`: `Available` | `Not Available` | `Not Applicable`.
  * `website_authenticity`: `Not Verified` (Permanently stated).
  * Score contribution = **$0$** (Does not penalize or discount score).
* **Pillar 3: Recruiter Identity:**  
  * `email_syntax`: `Valid` | `Invalid` | `Not Provided`.
  * `Corporate domain alignment observed`: Score contribution = **$0$**.
  * `Domain mismatch`: Emits `DOMAIN_MISMATCH` indicator (+20).
  * `Public webmail`: Emits `RECRUITER_PUBLIC_WEBMAIL` indicator (+15).
  * `Unable to assess`: Score contribution = **$0$**.
* **Pillar 4: Offer Credibility:**  
  * Summarizes presence of behavioral red flags (`Critical Red Flag`, `Potential Concern`, `No Red Flags Detected`).

---

## 10. Narrative & Impersonation Notice Generation

The engine automatically constructs:
* **Executive Summary:** Explains the primary reason for the score using measured, evidence-based phrasing.
* **Company Impersonation Notice:** Emitted whenever:  
  `company_existence == "LISTED_IN_REFERENCE_DATASET"` **AND** (`recruiter_identity == "Potential Concern"` **OR** `risk_score >= 26`).  
  *Standard Text:* *"A company named '[Company Name]' matches an entry in the local reference dataset. However, this recruiter used a free public webmail address or mismatched domain. A name match in an offline reference catalog does not establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity."*
* **Score Disclaimer:** Explains that the risk score is a heuristic screening index and a score of 0 does not constitute a legal or factual guarantee of safety.

---
*End of Document `docs/phase-3/risk-engine-specification.md`*
