# Phase 3 — Backend Security Specification
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-006`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Security Architecture & Defensive Engineering  

---

## 1. Security Architecture Principles

The backend security model focuses on defensive input validation, complete network isolation, privacy preservation, and strict boundary controls.

> [!NOTE]
> The security controls documented herein define mandatory implementation standards for Phase 3+. They are not claimed to be active until explicitly implemented and tested.

---

## 2. Server-Side Input Validation & Sanitization

1. **Defense-in-Depth:** Client-side validation is treated strictly as an ergonomic user-experience enhancement. The backend validates all inputs independently.
2. **Explicit Whitelisting & Bounds:**
   * `company_name`: Stripped of leading/trailing whitespace. Must satisfy $2 \le \text{length} \le 150$. Rejects whitespace-only submissions.
   * `offer_text`: Constrained to $30 \le \text{length} \le 10,000$ characters.
   * Required enum fields:
     * `payment_requested`: Validated strictly against `("yes", "no")` (rejects `"not_sure"`).
     * `credentials_requested` and `personal_documents_requested` (replacing retired `sensitive_info_requested`): Validated independently against `("yes", "no", "not_sure")`.
   * Conditional payment fields: When `payment_requested == "yes"`, validates required `payment_amount` ($1 \le \text{trimmed length} \le 50$), structured `payment_purpose` enum (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`), and optional `payment_purpose_details` (max 200 trimmed chars). When `payment_requested == "no"`, rejects stale non-null conditional payment values. Rejects unknown/retired keys (including `payment_required_for_opportunity`, `internship_duration`, `stipend_info`, `sensitive_info_requested`).
   * `Content-Type`: Strictly checked for `application/json`; unsupported types rejected with $415\text{ Unsupported Media Type}$.
   * Request Payload Ceiling: Enforces `MAX_CONTENT_LENGTH = 1 * 1024 * 1024` ($1\,\text{MB}$). Payloads exceeding this limit receive $413\text{ Payload Too Large}$.
3. **Robust XSS Defense (Output Encoding & DOM Handling):**
   * The application does **not** rely on fragile HTML tag stripping or regex sanitization as its primary XSS defense.
   * Text excerpts returned in the JSON payload (such as matched evidence snippets and user-supplied company names) must be rendered by the frontend strictly via text-based DOM properties (`element.textContent`) rather than raw HTML interpolation (`element.innerHTML`), completely neutralizing script injection.

---

## 3. Network Isolation & SSRF Neutralization

Because the user submits an arbitrary `company_website` URL or domain, the system enforces absolute network boundaries:

### 3.1 Network Prohibitions in Initial Prototype
* **Zero Outbound HTTP/HTTPS Traffic:** The backend does **not** make outbound HTTP requests, does not download remote HTML, and does not crawl websites.
* **Zero Outbound DNS Socket Queries:** Live DNS resolution has been removed from the initial prototype and deferred to future releases.
* **No External Public Suffix List Lookups:** Evaluates hostname structure locally using regex without calling external APIs or requiring heavy PSL libraries.
* **SSRF Neutralization:** By completely prohibiting outbound socket connections and network lookups in the initial prototype, Server-Side Request Forgery (SSRF) attack vectors (including cloud-metadata probing at `169.254.169.254` and local network port scanning) are **100% neutralized by design**.
* **Hermetic Local Execution:** All operations execute in-memory with local string parsing and reference file reading.

---

## 4. Hostname Syntax Validation & Boundaries

### 4.1 Scope of Local Hostname Check
The backend verifies that `company_website` conforms to basic structural rules:
* Extracts hostname from HTTP/HTTPS URLs.
* Verifies label length ($1 \le \text{label} \le 63$), total length ($\le 253$), and valid alphanumeric/hyphen characters.

### 4.2 Boundaries & What is NOT Verified
* Does not verify whether the domain is actually registered.
* Does not verify whether an active web server or IP address exists.
* Does not verify whether the website is owned by the named company.
* Website Authenticity is explicitly returned as **`Not Verified`**.

---

## 5. Privacy & Data Handling Controls

1. **Stateless Execution:** The application executes in-memory. No complete submissions, full offer texts, or recruiter contact details are stored in database tables or flat files.
2. **Zero PII in Logs:**
   * Server operational logs capture only HTTP verb, status code, and latency in milliseconds.
   * **Strictly Prohibited in Logs:** User offer texts, recruiter email addresses, company names, or applicant inputs.
3. **Hosting Infrastructure Distinction:** Application software enforces zero data retention. Complete infrastructure privacy requires verifying that reverse proxies and cloud ingress controllers are also configured with minimal operational access logging.

---

## 6. Future File Upload Security (Reference Note for Later Phases)

File uploads are **completely excluded** from the initial prototype. For future phases, the following security prerequisites must be met before implementation:
* Verification of binary magic-byte signatures (PDF `%PDF-`, PNG `\x89PNG`, JPEG `\xFF\xD8\xFF`, WEBP `RIFF`).
* Enforced $5\,\text{MB}$ file size ceiling.
* Storage in isolated temporary directories with randomized UUID filenames.
* Guaranteed immediate deletion post-parsing via `try...finally` blocks.
* Prohibiting execution permissions on temporary upload directories.

---

## 7. Safe Error Responses

* Under no circumstance will unhandled Python tracebacks, file paths, or module versions be exposed to API consumers.
* Production $500\text{ Internal Server Error}$ responses return a static, generic error message:  
  `{"error": "InternalServerError", "message": "An error occurred while assessing the offer. Your data was not saved. Please try again."}`

---
*End of Document `docs/phase-3/security-specification.md`*
