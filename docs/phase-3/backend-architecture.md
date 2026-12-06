# Phase 3 — Backend Architecture Plan
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-001`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Backend Core & Service Architecture  

---

## 1. Architectural Principles & Overview

The backend architecture for the **Internship Scam Detector** is engineered as a lightweight, robust, deterministic, and explainable RESTful service adhering to the core project philosophy:
> **"One page. One purpose. One clear result."**

### Core Architectural Directives:
1. **Stateless Request-Response Execution:** The backend operates without user sessions, student accounts, or persistent offer storage. A single HTTP `POST` request with JSON data provides the verification inputs, and the backend returns the complete evaluation payload.
2. **Simplicity over Abstraction:** Components are separated only where clear functional boundaries exist (routing, validation, verification, scoring). Generic base classes, deep inheritance hierarchies, and redundant wrapper layers are strictly avoided.
3. **Realistic Verification Boundaries & Hostname Syntax Validation:** The backend relies strictly on verifiable local mechanisms (local curated reference dataset, RFC hostname syntax validation, domain extraction, and regex text heuristics). The initial website check performs hostname syntax validation and domain extraction; it does **not** claim to verify public suffix validity, DNS registration, active web hosting, ownership, or company authenticity. No external network dependencies or public-suffix libraries are introduced.
4. **Local Reference Dataset Scope & Limitations:** The company verifier determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset (`known_companies.json`). It uses explicit statuses (`LISTED_IN_REFERENCE_DATASET`, `NOT_FOUND_IN_REFERENCE_DATASET`, `UNABLE_TO_DETERMINE`). A match does **not** establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity.
5. **Narrowed Critical Credential Scope:** `SENSITIVE_CREDENTIALS` (+65) is strictly reserved for requests soliciting account passwords, OTPs, net banking logins, account access codes, or blank cheques. Standard onboarding information (e.g., educational certificates, address proof, or government ID copies collected for lawful payroll processing) does not constitute credential theft and must not trigger critical red flags.
6. **Separation of Warnings from Unavailable Checks:** The `warning_indicators` array contains **only actual triggered findings with positive score contributions** (> 0 points). Missing or unavailable checks are never emitted as scored indicators; they are structured cleanly in `unverified_checks`.
7. **Measured, Evidence-Based Explanations:** Explanations avoid universal absolutes (such as "legitimate employers never charge money") and instead explain that conditioning an appointment, job offer, or completion certificate on mandatory candidate fees is a serious warning sign commonly associated with recruitment scams.
8. **Event-Specific Deduplication:** Structured form findings suppress text-detected findings only when both refer to the same underlying event (e.g. reported registration fee matching the text fee). When the prototype cannot reliably distinguish separate transactions from unstructured text, conservative deduplication prevents artificial double-counting.
9. **No File Uploads in Initial Scope:** In accordance with Phase 2 scope decisions, the initial API accepts strictly structured JSON. File upload and document parsing infrastructure are completely excluded from this implementation phase.
10. **Deferred Database Initialization:** The application executes in-memory. SQLite and SQLAlchemy table creation is formally deferred.

---

## 2. Directory Structure & Layout

The backend structure is clean, modular, and minimal:

```
internship-scam-detector/
├── app/
│   ├── __init__.py                 # Application factory (create_app)
│   ├── config.py                   # Environment configuration (Dev, Test, Prod)
│   ├── routes/
│   │   ├── __init__.py
│   │   └── api.py                  # API blueprint: POST /api/assess, GET /api/health
│   ├── validators/
│   │   ├── __init__.py
│   │   └── assessment_validator.py # Request schema & JSON payload validation
│   ├── services/
│   │   ├── __init__.py
│   │   └── assessment_service.py   # Pipeline orchestrator (calls verifiers & engine)
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── risk_engine.py          # Additive rule-based scoring engine & aggregator
│   │   └── indicators.py           # Catalog of warning indicator definitions (8-field schema)
│   ├── verifiers/
│   │   ├── __init__.py
│   │   ├── company_verifier.py     # Local reference dataset lookup (known_companies.json)
│   │   ├── domain_verifier.py      # Hostname syntax validation & domain extraction
│   │   └── recruiter_verifier.py   # Recruiter email domain extraction & webmail classifier
│   └── data/
│       └── known_companies.json    # Curated offline reference dataset with source metadata
├── tests/
│   ├── conftest.py                 # Pytest fixtures and test client
│   ├── test_api_assess.py          # Endpoint integration tests
│   ├── test_assessment_validator.py# Request validation unit tests
│   ├── test_risk_engine.py         # Heuristic scoring, precedence & de-duplication tests
│   └── test_verifiers.py           # Verification provider tests (syntax, seed file, webmail)
├── docs/                           # Project specifications & reference documents
├── requirements.txt                # Python dependencies (Flask, pytest)
└── wsgi.py                         # Application entry point for execution
```

---

## 3. Application Lifecycle & Factory Pattern

### 3.1 Entry Point (`wsgi.py`)
```python
# Conceptual Entry Point
from app import create_app

app = create_app()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=False)
```

### 3.2 Application Factory (`app/__init__.py`)
The factory initializes the Flask instance and configures:
* **Configuration Loading:** Reads settings from `config.py` based on `FLASK_ENV` (`DevelopmentConfig`, `TestingConfig`, `ProductionConfig`).
* **Blueprint Registration:** Registers the API blueprint under the `/api` prefix.
* **CORS Policy:** Restricts allowed origins to same-origin in production, enabling smooth local development.
* **Central Error Handlers:** Catches standard HTTP errors (400, 404, 405, 413, 415, 500) and formats them into consistent JSON structures, suppressing internal stack traces.

---

## 4. Layer Responsibilities & Separation of Concerns

```
+───────────────────────────────────────────────────────────────────────────+
| 1. HTTP ROUTING & CONTROLLER LAYER (`app/routes/api.py`)                  |
|    - Receives HTTP POST /api/assess (Content-Type: application/json)      |
|    - Invokes Validator; returns 400 Bad Request on malformed inputs       |
|    - Passes sanitized dictionary to AssessmentService                     |
|    - Formats service output into standard JSON HTTP response              |
+─────────────────────────────────────┬─────────────────────────────────────+
                                      │ Sanitized Payload
                                      ▼
+───────────────────────────────────────────────────────────────────────────+
| 2. ORCHESTRATION SERVICE LAYER (`app/services/assessment_service.py`)      |
|    - Manages pipeline execution flow (fast, sequential in-memory)         |
|    - Invokes CompanyVerifier, DomainVerifier, and RecruiterVerifier       |
|    - Forwards verification outputs & offer text to RiskEngine             |
|    - Assembles final assessment dictionary (score, pillars, warnings)     |
|    - Assembles unverified_checks for missing or unavailable checks        |
+──────────────────┬──────────────────┬──────────────────┬──────────────────+
                   │                  │                  │
                   ▼                  ▼                  ▼
+──────────────────────+ +──────────────────────+ +──────────────────────+
| CompanyVerifier      | | DomainVerifier       | | RecruiterVerifier    |
| - Local seed lookup  | | - Hostname syntax    | | - Email syntax check |
| - Status: LISTED /   | | - Domain extraction  | | - Webmail detection  |
|   NOT_FOUND /        | | - Status: Valid /    | | - Domain comparison  |
|   UNABLE_TO_DETERMINE| |   Invalid / Not Prov | | - Status: Observed / |
|                      | | - Auth: Not Verified | |   Mismatch / Webmail |
+──────────────────────+ +──────────────────────+ +──────────────────────+
                   │                  │                  │
                   └──────────────────┼──────────────────┘
                                      │ Verification Results & Offer Text
                                      ▼
+───────────────────────────────────────────────────────────────────────────+
| 3. HEURISTIC RISK ENGINE (`app/engine/risk_engine.py`)                    |
|    - Evaluates offer text and questionnaire responses against red flags   |
|    - Enforces standardized finding status taxonomy (USER_REPORTED, etc.)  |
|    - Narrows SENSITIVE_CREDENTIALS to passwords, OTPs, banking secrets    |
|    - Applies event-specific de-duplication rules                          |
|    - Computes additive heuristic score (0–100 index, capped at 100)       |
|    - Maps to approved categories: Low (0-25), Potential (26-60), High (61)|
|    - Formulates measured, evidence-based recommendations                  |
+───────────────────────────────────────────────────────────────────────────+
```

---

## 5. Configuration & Environment Strategy

Configuration settings are centralized in `app/config.py`:
* **`Config` (Base):**
  * `MAX_CONTENT_LENGTH = 1 * 1024 * 1024` ($1\,\text{MB}$ JSON payload ceiling).
  * `JSON_SORT_KEYS = False`.
* **`DevelopmentConfig`:**
  * `DEBUG = True`.
  * `TESTING = False`.
* **`TestingConfig`:**
  * `DEBUG = False`.
  * `TESTING = True`.
* **`ProductionConfig`:**
  * `DEBUG = False`.
  * `TESTING = False`.

---

## 6. Error Handling Architecture

The backend implements unified, secure JSON error responses:
1. **Client Validation Errors ($400\text{ Bad Request}$):** Returns a structured dictionary of field-specific validation failures.
2. **Unsupported Media Type ($415\text{ Unsupported Media Type}$):** Returns structured JSON when `Content-Type` is not `application/json`.
3. **Payload Too Large ($413\text{ Payload Too Large}$):** Emitted if JSON payload exceeds $1\,\text{MB}$.
4. **Internal Server Error ($500\text{ Internal Server Error}$):**
   * Logs full traceback internally via Python's standard `logging` module.
   * Returns a sanitized client response:  
     `{"error": "InternalServerError", "message": "An error occurred while assessing the offer. Your data was not saved. Please try again."}`
   * Never leaks file paths, module versions, or raw stack traces.

---

## 7. Testing Strategy Architecture

The backend test suite is organized under `tests/` using `pytest`:
* **Hermetic & Offline:** Test runs make zero live network calls. All local verifiers execute purely in-memory. Execution latency is under 50ms per test.
* **Granular Coverage:** Dedicated test suites for validation rules, individual verification providers, heuristic pattern matchers, and scoring de-duplication.
* **Deterministic Verification:** 25 mandatory scenario test cases validating scoring thresholds, payment condition nuances, webmail-domain precedence, credential narrowing, and boundary conditions.

---
*End of Document `docs/phase-3/backend-architecture.md`*
