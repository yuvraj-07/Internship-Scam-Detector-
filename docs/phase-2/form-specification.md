# Phase 2 — Form Specification: Internship Scam Detector
**Document ID:** `DOC-P2-003`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Overview & Data Handling Principles

The verification form is the core interaction vehicle for the entire utility. To ensure student trust and transparent data handling:
* **Category A (Data Collected):** The form captures only data points directly necessary to evaluate the credibility of an internship offer (company name/website, recruiter name/email, role, duration, stipend, offer text, payment/credential answers, and optional evidence upload).
* **No Sensitive Student Identification:** The application never solicits student national identity numbers (Aadhaar, SSN, PAN), personal passwords, bank account details, or debit card credentials.
* **Category B (Temporarily Processed):** All form data is analyzed transiently in application memory during the assessment request lifecycle.
* **Category C (Persistently Stored):** No complete submissions, full offer texts, or recruiter contact details are stored in permanent databases. Database persistence for assessment logs is provisional and pending approval.

---

## 2. Complete Field Dictionary & Validation Rules

### Group 1: Company Details

#### Field 1.1: Company Name
* **Field ID / Name:** `company_name`
* **Label:** `Company Name`
* **Requirement:** **Required** (`*`)
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., Acme Technologies Pvt Ltd`
* **Helper Text:** `Enter the full trading or corporate name mentioned in your offer.`
* **Validation Rules:**
  * Minimum length: 2 characters (trimmed).
  * Maximum length: 150 characters (trimmed).
  * Supports Unicode/Hindi text; rejects empty or whitespace-only input.
* **Error Messages:**
  * *Missing:* `"Please enter the company name mentioned in the offer."`
  * *Too Short:* `"Company name must be at least 2 characters long."`
  * *Too Long:* `"Company name cannot exceed 150 characters."`

#### Field 1.2: Company Website
* **Field ID / Name:** `company_website`
* **Label:** `Company Website (Optional)`
* **Requirement:** **Optional**
* **Input Type:** URL / Text (`<input type="url">`)
* **Placeholder:** `e.g., https://www.acmetech.com`
* **Helper Text:** `Include the link provided in the offer letter, email, or posting.`
* **Validation Rules:**
  * Maximum length: 255 characters.
  * Format: Standard URL or valid domain syntax (e.g., `acmetech.com` or `https://acmetech.com`). Automatically prepends `https://` if protocol omitted.
* **Error Messages:**
  * *Malformed URL:* `"Please enter a valid website address (e.g., https://example.com or example.com)."`

#### Field 1.3: Recruiter Name
* **Field ID / Name:** `recruiter_name`
* **Label:** `Recruiter Name (Optional)`
* **Requirement:** **Optional**
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., Priya Sharma`
* **Helper Text:** `Name of the hiring manager, HR coordinator, or sender.`
* **Validation Rules:**
  * Maximum length: 100 characters.

#### Field 1.4: Recruiter Email Address
* **Field ID / Name:** `recruiter_email`
* **Label:** `Recruiter Email (Optional)`
* **Requirement:** **Optional**
* **Input Type:** Email (`<input type="email">`)
* **Placeholder:** `e.g., priya@acmetech.com or acmehr@gmail.com`
* **Helper Text:** `Email address used to contact you. Note: Free webmail (Gmail, Yahoo) is common for individuals and is a weak warning indicator, not proof of fraud.`
* **Validation Rules:**
  * Standard RFC 5322 email syntax validation.
  * Maximum length: 150 characters.
* **Error Messages:**
  * *Malformed Email:* `"Please enter a valid email address format (e.g., name@domain.com)."`

---

### Group 2: Internship Details

#### Field 2.1: Internship Role / Title
* **Field ID / Name:** `internship_role`
* **Label:** `Internship Role / Title`
* **Requirement:** **Required** (`*`)
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., Data Analyst Intern, Frontend Developer Intern`
* **Helper Text:** `The specific position or job designation described in the offer.`
* **Validation Rules:**
  * Minimum length: 2 characters.
  * Maximum length: 120 characters.
* **Error Messages:**
  * *Missing:* `"Please enter the internship role or job title."`

#### Field 2.2: Internship Duration
* **Field ID / Name:** `duration` *(replaces retired `internship_duration`)*
* **Label:** `Internship Duration (Optional)`
* **Requirement:** **Optional**
* **Input Type:** Text or Select (`<input type="text">` / `<select>`)
* **Validation Rules:**
  * Maximum length: 50 characters (trimmed).
  * Rejects whitespace-only input if supplied; omitted/`null` normalizes to `None`.
* **Helper Text:** `Expected tenure of the internship (e.g., 3 Months, 12 weeks).`

#### Field 2.3: Stipend Information
* **Field ID / Name:** `stipend` *(replaces retired `stipend_info`)*
* **Label:** `Stipend Information (Optional)`
* **Requirement:** **Optional**
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., ₹15,000 / month, Unpaid, or Performance-based`
* **Helper Text:** `Mention whether stipend is fixed, variable, performance-linked, or unpaid.`
* **Validation Rules:**
  * Maximum length: 100 characters (trimmed).
  * Rejects whitespace-only input if supplied; omitted/`null` normalizes to `None`.

#### Field 2.4: Internship Description or Offer Text
* **Field ID / Name:** `offer_text`
* **Label:** `Internship Description or Offer Text`
* **Requirement:** **Required** (`*`)
* **Input Type:** Textarea (`<textarea rows="6">`)
* **Placeholder:** `Paste the complete offer email body, WhatsApp message, or job listing text here...`
* **Helper Text:** `Include key details like responsibilities, interview summary, and onboarding instructions. More text yields more accurate analysis.`
* **Validation Rules:**
  * Minimum length: 30 characters (trimmed).
  * Maximum length: 10,000 characters (trimmed).
* **Error Messages:**
  * *Missing:* `"Please paste the offer description or communication text."`
  * *Too Short:* `"Please provide at least 30 characters of the offer text so our system can analyze it effectively."`
  * *Too Long:* `"Offer text cannot exceed 10,000 characters."`

---

### Group 3: Payment & Suspicious Requests (Progressive Disclosure)

#### Field 3.1: Payment Solicited Question
* **Field ID / Name:** `payment_requested`
* **Label:** `Is the recruiter asking you to pay money as a condition of getting the internship, starting the internship, or receiving the promised certificate?`
* **Requirement:** **Required** (`*`)
* **Input Type:** Radio Segmented Group (`<input type="radio">`)
* **Choices:**
  * `yes` — **Yes**
  * `no` — **No**
  * *(Note: `not_sure` is retired and not accepted.)*
* **Default Selection:** **None (No preselected default; explicit selection is mandatory)**.
* **Helper Text:** `Genuine corporate internships do not condition selection, starting work, or completion certificates on candidate payments.`
* **Trigger Behavior:** Selecting `yes` immediately unhides conditional subfields 3.2, 3.3, and optional 3.4. Selecting `no` collapses them and clears/omits values so stale conditional payment fields are not submitted.
* **Error Message (if unselected on submit):** `"Please select whether the recruiter is asking you to pay money (Yes or No)."`

#### Field 3.2: Payment Amount (Conditional)
* **Field ID / Name:** `payment_amount`
* **Label:** `Requested Payment Amount`
* **Requirement:** **Required if `payment_requested == 'yes'`**; must be omitted or `null` when `payment_requested == 'no'` (non-null stale values are rejected).
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., ₹2,500 or $50`
* **Helper Text:** `State the fee amount requested by the recruiter.`
* **Validation Rules (when active):**
  * Non-empty after trimming ($1 \le \text{trimmed length} \le 50$).
* **Error Messages (when active):**
  * *Missing:* `"Please specify the amount you were asked to pay."`

#### Field 3.3: Primary Purpose of Payment (Conditional)
* **Field ID / Name:** `payment_purpose`
* **Label:** `Stated Purpose for Payment`
* **Requirement:** **Required if `payment_requested == 'yes'`**; must be omitted or `null` when `payment_requested == 'no'` (non-null stale values are rejected).
* **Input Type:** Select Dropdown (`<select>`)
* **Options:**
  * `Select purpose...` (Default prompt)
  * `registration` — Registration / Onboarding / Processing Fee
  * `training` — Training / Induction Material Fee
  * `equipment` — Laptop / Equipment / Deposit Charge
  * `certificate` — Certificate / Evaluation Fee
  * `independent_course` — Independent Course Charge Linked to Offer
  * `other` — Other Reason
* **Helper Text:** `Provides context on the stated fee reason (does not independently determine risk score).`
* **Validation Rules (when active):**
  * Must be one of the 6 defined enum values (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`). `not_sure` and unrestricted free text are rejected.
* **Error Messages (when active):**
  * *Missing:* `"Please select the stated reason or purpose for the payment."`

#### Field 3.4: Payment Explanation Details (Optional Conditional)
* **Field ID / Name:** `payment_purpose_details`
* **Label:** `Additional Payment Explanation (Optional)`
* **Requirement:** **Optional when `payment_requested == 'yes'`**; must be omitted or `null` when `payment_requested == 'no'` (non-null stale values are rejected).
* **Input Type:** Text (`<input type="text">`)
* **Placeholder:** `e.g., Requested before orientation kit dispatch`
* **Helper Text:** `Optional details describing what the recruiter asked you to pay for.`
* **Validation Rules (when active):**
  * Maximum length: 200 characters (trimmed). Rejects whitespace-only input if provided; preserves trimmed student text (including Unicode/Hindi).

#### Field 3.5: Account Credentials & Security Secrets Solicited
* **Field ID / Name:** `credentials_requested` *(replaces one half of retired `sensitive_info_requested`)*
* **Label:** `Does the recruiter ask for account passwords, OTPs, net banking logins, PINs, or blank cheques?`
* **Requirement:** **Required** (`*`)
* **Input Type:** Radio Segmented Group (`<input type="radio">`)
* **Choices:**
  * `yes` — **Yes**
  * `no` — **No**
  * `not_sure` — **Not sure**
* **Default Selection:** **None (No preselected default; explicit selection is mandatory)**.
* **Helper Text:** `Covers login passwords, SMS/email OTPs, net banking credentials, UPI/ATM PINs, access codes, or blank signed cheques.`
* **Error Message (if unselected on submit):** `"Please select whether the recruiter asks for sensitive account credentials (Yes, No, or Not sure)."`

#### Field 3.6: Personal Identity & Onboarding Documents Solicited
* **Field ID / Name:** `personal_documents_requested` *(replaces the other half of retired `sensitive_info_requested`)*
* **Label:** `Does the recruiter ask for personal or onboarding identity documents (e.g., resume, college ID, certificates, Aadhaar/PAN copy)?`
* **Requirement:** **Required** (`*`)
* **Input Type:** Radio Segmented Group (`<input type="radio">`)
* **Choices:**
  * `yes` — **Yes**
  * `no` — **No**
  * `not_sure` — **Not sure**
* **Default Selection:** **None (No preselected default; explicit selection is mandatory)**.
* **Helper Text:** `Tracked independently from account credentials; standard HR onboarding document requests do not trigger critical credential-theft flags.`
* **Error Message (if unselected on submit):** `"Please select whether personal or identity documents are requested (Yes, No, or Not sure)."`

---

### Group 4: Supporting Evidence (Deferred from Initial JSON API Scope)

> [!NOTE]
> `evidence_file` file uploads are **excluded/deferred** from the active Stage 2–3 JSON-only API contract (`POST /api/assess`).

#### Field 4.1: Offer Document or Screenshot Upload (Deferred)
* **Field ID / Name:** `evidence_file` *(Deferred)*
* **Label:** `Offer Letter or Email Screenshot (Future Phase)`
* **Requirement:** **Deferred**
* **Input Type:** File Input (`<input type="file" accept=".pdf,.png,.jpg,.jpeg,.webp">`)
* **Helper Text:** `Deferred from initial JSON prototype; evaluation works directly from the structured form inputs and pasted offer text above.`
* **Future Validation Rules (when enabled):**
  * Allowed extensions: `.pdf`, `.png`, `.jpg`, `.jpeg`, `.webp`.
  * Allowed MIME types: `application/pdf`, `image/png`, `image/jpeg`, `image/webp`.
  * Maximum file size: $5\,\text{MB}$ ($5,242,880\,\text{bytes}$).

---

## 3. Form Field Specification Reference Table

| Field Name | Type | Req? | Conditional On | Min/Max Limits | Default / Normalized Missing Value |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `company_name` | Text | **Yes** | None | 2 – 150 trimmed chars | Required (no default) |
| `company_website` | URL / Text | No | None | Max 255 chars (syntax checked) | `None` if omitted/`null` |
| `recruiter_name` | Text | No | None | Max 100 trimmed chars | `None` if omitted/`null` |
| `recruiter_email` | Email | No | None | Max 150 chars (syntax checked) | `None` if omitted/`null` |
| `internship_role` | Text | **Yes** | None | 2 – 120 trimmed chars | Required (no default) |
| `duration` | Text / Select | No | None | Max 50 trimmed chars | `None` if omitted/`null` |
| `stipend` | Text | No | None | Max 100 trimmed chars | `None` if omitted/`null` |
| `offer_text` | Textarea | **Yes** | None | 30 – 10,000 trimmed chars | Required (no default) |
| `payment_requested` | Radio | **Yes** | None | Enum: `yes` / `no` | **`None` (Must select)** |
| `payment_amount` | Text | **Cond** | `payment_requested == 'yes'` | 1 – 50 trimmed chars | `None` when `no` |
| `payment_purpose` | Select | **Cond** | `payment_requested == 'yes'` | Enum: `registration`, `training`, `equipment`, `certificate`, `independent_course`, `other` | `None` when `no` |
| `payment_purpose_details` | Text | **Opt (Cond)** | Optional when `payment_requested == 'yes'` | Max 200 trimmed chars | `None` if omitted/`null` or when `no` |
| `credentials_requested` | Radio | **Yes** | None | Enum: `yes` / `no` / `not_sure` | **`None` (Must select)** |
| `personal_documents_requested` | Radio | **Yes** | None | Enum: `yes` / `no` / `not_sure` | **`None` (Must select)** |

> **Retired Legacy Field Names (Not Accepted in Active Contract):** `internship_duration` (use `duration`), `stipend_info` (use `stipend`), `sensitive_info_requested` (split into `credentials_requested` and `personal_documents_requested`), and `payment_required_for_opportunity` (removed).

---
*End of Document `docs/phase-2/form-specification.md`*
