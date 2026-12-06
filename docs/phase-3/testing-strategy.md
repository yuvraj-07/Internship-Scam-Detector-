# Phase 3 — Backend Testing Strategy
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-007`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Test Automation & Verification Suites (`pytest`)  

---

## 1. Testing Framework & Philosophy

The backend test suite is constructed using **`pytest`**. Testing focuses on functional correctness, defensive input validation, deterministic scoring, boundary conditions, precedence suppression, and complete offline hermetic execution.

### Core Testing Mandates:
1. **Isolated & Hermetic Execution:** Test suites make **zero live network calls**. All verification operations execute strictly in-memory against local seed files and regex pattern catalogs.
2. **Deterministic Scenarios:** Given identical inputs, the risk engine must compute the exact same score, category, and indicators across all test runs.
3. **Fast Execution:** Every test scenario must execute in under $50\,\text{ms}$, allowing the complete test suite to execute in under $2\,\text{seconds}$.
4. **Standardized Taxonomy Verification:** Tests verify that finding statuses conform to `USER_REPORTED`, `DETECTED_IN_TEXT`, and `INDEPENDENTLY_VERIFIED`.
5. **Separation of Warnings & Unverified Checks:** Tests verify that `warning_indicators` contains **only actual triggered findings with positive score contributions** (> 0 points), while unperformed or unavailable checks are isolated in `unverified_checks`.
6. **Scope Alignment:** File upload tests are excluded; tests evaluate structured JSON endpoints exclusively.

---

## 2. Test Suite Organization

```
tests/
├── conftest.py                    # Shared pytest fixtures, Flask test client, mock fixtures
├── test_api_health.py             # Foundation health check and JSON error handler tests
├── test_assessment_validator.py   # Request schema, length bounds, whitespace rejection, enum checks
├── test_risk_engine.py            # Additive scoring logic, precedence rules, de-duplication, capping
├── test_verifiers.py              # Local seed lookup, hostname syntax validation, webmail classifier
└── test_api_assess.py             # End-to-end integration tests for POST /api/assess & GET /api/health
```

---

## 3. The 25 Mandatory Scenario Test Cases

The test suite must implement and pass all 25 mandatory scenario test cases:

| # | Test Scenario Name | Core Input Profile | Expected Indicators & Precedence | Score Math | Total Score & Category | Expected Output Attributes |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | **Legitimate Corporate Offer** | Listed company, matching corporate email, valid website, standard terms, no fees. | None triggered (Empty `warning_indicators`) | Baseline: 0 | **0** (`Low Concern`) | Company: `LISTED_IN_REFERENCE_DATASET`; Website: Valid syntax & Not Verified; `unverified_checks` populated; Disclaimer present |
| **2** | **Valid Minimal Input** | Only required fields provided (Company Name, Role, 30-char text, explicit "no" choices). | None triggered | Baseline: 0 | **0** (`Low Concern`) | HTTP 200; optional fields listed in `unverified_checks` |
| **3** | **Upfront Fee as Condition of Selection** | `payment_requested == "yes"`, `amount: "₹2,500"`, `purpose: "registration"`. | `FEE_UPFRONT_DEMAND` (USER_REPORTED) | +65 | **65** (`High Risk`) | Finding status: `USER_REPORTED`; Offer: Critical Red Flag; Measured explanation |
| **4** | **Payment Demand with `other` Purpose Context** | `payment_requested == "yes"`, `amount: "₹1,500"`, `purpose: "other"`, `payment_purpose_details: "Portal badge charge"`. | `FEE_UPFRONT_DEMAND` (USER_REPORTED); no separate `other` penalty | +65 | **65** (`High Risk`) | Context preserved; `PAYMENT_PURPOSE_UNCLEAR` removed; score driven by `payment_requested == "yes"` |
| **5** | **No Mandatory Payment Requested** | `payment_requested == "no"`, no conditional fee fields (e.g., unconditioned optional equipment/course excluded). | None (No fee penalty) | Baseline: 0 | **0** (`Low Concern`) | No payment demand inferred when `payment_requested == "no"` |
| **6** | **Sensitive Credentials Demand** | `credentials_requested == "yes"` (passwords, OTPs, net banking, blank cheques); `personal_documents_requested == "no"`. | `SENSITIVE_CREDENTIALS` (USER_REPORTED) | +65 | **65** (`High Risk`) | Finding status: `USER_REPORTED`; strictly credential theft (separate `personal_documents_requested == "yes"` adds 0 points) |
| **7** | **Fee Mentioned in Offer Text** | `payment_requested == "no"`, text: `"must pay Rs 2500 training fee before start"`. | `FEE_SUSPECTED_TEXT` (DETECTED_IN_TEXT) | +35 | **35** (`Potential Concern`) | Finding status: `DETECTED_IN_TEXT`; matched snippet |
| **8** | **Sensitive Credentials in Text**| `credentials_requested == "no"`, text: `"send net banking password and OTP"`. | `SENSITIVE_INFO_TEXT` (DETECTED_IN_TEXT) | +35 | **35** (`Potential Concern`) | Finding status: `DETECTED_IN_TEXT`; matched snippet; strictly security credentials (excludes blank cheques) |
| **9** | **Recruiter Public Webmail** | Clean offer, `recruiter_email: "founder@gmail.com"`, no fees. | `RECRUITER_PUBLIC_WEBMAIL` (`INDEPENDENTLY_VERIFIED`) | +15 | **15** (`Low Concern`) | Recruiter: Public webmail; weak signal (NOT High Risk). `INDEPENDENTLY_VERIFIED` verifies only email-provider classification against the local curated public-webmail reference list — not recruiter identity, employment, authorization to represent the company, or internship authenticity |
| **10**| **Domain Mismatch (Corporate)** | `company_website: "acmetech.com"`, `recruiter_email: "hr@staffing-agency.com"`. | `DOMAIN_MISMATCH` (DERIVED_FROM_SUBMITTED_INPUT) | +20 | **20** (`Low Concern`) | Corporate domain mismatch; status: DERIVED_FROM_SUBMITTED_INPUT |
| **11**| **Webmail Suppresses Domain Mismatch**| `company_website: "acmetech.com"`, `recruiter_email: "priya@gmail.com"`. | Emits `RECRUITER_PUBLIC_WEBMAIL` (`INDEPENDENTLY_VERIFIED`, +15; verifies provider classification only); **suppresses** `DOMAIN_MISMATCH`. | +15 | **15** (`Low Concern`) | Precedence rule verified; no double-penalty |
| **12**| **Structured Fee Suppresses Text Fee**| `payment_requested == "yes"` (+65) AND text says `"pay Rs 2500 training fee"` (+35) for same fee. | Emits `FEE_UPFRONT_DEMAND` (+65); **suppresses** `FEE_SUSPECTED_TEXT`. | +65 | **65** (`High Risk`) | Event-specific de-duplication verified; 1 fee indicator emitted |
| **13**| **Structured Credential Suppresses Text**| `credentials_requested == "yes"` (+65) AND text says `"send bank password"`. | Emits `SENSITIVE_CREDENTIALS` (+65); **suppresses** `SENSITIVE_INFO_TEXT`. | +65 | **65** (`High Risk`) | Event-specific de-duplication verified; 1 credential indicator |
| **14**| **Compound Scam & Score Capping** | Explicit fee (65), sensitive credentials (65), webmail (15), urgency (15). | Multiple active indicators | 65+65+15+15 = 160 $\to$ cap 100 | **100** (`High Risk`) | Total score capped cleanly at 100 |
| **15**| **Invalid Hostname Syntax Handling** | `company_website: "ht!tp:///invalid--domain%%"`. | None | Validation Handling | **HTTP 400** or `domain_syntax: Invalid` | Rejects or flags invalid syntax gracefully; no 500 |
| **16**| **Missing Optional Information** | `company_website`, `recruiter_name`, `recruiter_email` omitted. | None | Baseline: 0 | **0** (`Low Concern`) | Listed in `unverified_checks`; zero penalty added; `warning_indicators` is empty |
| **17**| **Payload Too Large / Long Input** | Payload body > 1 MB or `offer_text` > 10,000 characters. | None | Size Rejection | **HTTP 413 / 400** | Structured error response returned |
| **18**| **Special Characters & XSS Safety** | Offer text includes `<script>alert('xss')</script>` or `' OR 1=1--`. | Pattern evaluated | Evaluated safely | **HTTP 200** | Output returned verbatim; safe DOM textContent rendering |
| **19**| **Non-ASCII / International Chars** | Inputs in Hindi/Unicode (e.g. `"टाटा कंसल्टेंसी"`, `"₹2,500"`). | Unicode handled | Evaluated safely | **HTTP 200** | Processed without encoding errors |
| **20**| **Whitespace-Only Fields Rejected** | `company_name: "   "`, `offer_text: "       "`. | None | Validation Error | **HTTP 400** | Returns field-specific error messages |
| **21**| **Known Reference Company Match** | `company_name: "Tata Consultancy Services"` (in local seed file). | None | Baseline: 0 | **0** (`Low Concern`) | Status: `LISTED_IN_REFERENCE_DATASET`; Score contribution: 0 (No discount) |
| **22**| **Known High-Risk Pattern Match**| Text: `"Selected directly without interview, offer expires in 2 hours"`. | `NO_INTERVIEW_OFFER` (+20, Moderate), `HIGH_PRESSURE_URGENCY` (+15, Weak) | 20 + 15 = 35 | **35** (`Potential Concern`) | Behavioral patterns detected in text |
| **23**| **Empty Request Body** | Empty JSON `{}` submitted to `POST /api/assess`. | None | Validation Error | **HTTP 400** | Structured validation error listing missing required fields |
| **24**| **Malformed JSON Body** | Malformed syntax (e.g. `{bad_json:`) submitted. | None | JSON Parse Error | **HTTP 400** | Returns structured `ValidationError` JSON |
| **25**| **Offline Hermetic Execution** | Execute full pipeline with zero network connections. | All verifiers | Evaluated locally | **HTTP 200 (< 50ms)** | Zero socket operations; 100% offline pass |

---

## 4. Execution Protocol (`pytest`)

When backend implementation is approved, the test suite will be executed with:
```bash
pytest -v --tb=short tests/
```

*All 25 test cases must execute offline and pass before backend implementation can be certified.*

---
*End of Document `docs/phase-3/testing-strategy.md`*
