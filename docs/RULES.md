# Project Development & Engineering Rules
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-REF-RULES`  
**Document Status:** Mandatory Engineering Policy — Approved Reference  
**Version:** 1.2.1  

---

## 1. Core Engineering Principles

Every engineer, agent, and contributor working on this repository must strictly adhere to these twelve principles:

1. **Follow the Approved Architecture and Scope:**  
   Implement only what is specified in `PRD.md`, `ARCHITECTURE.md`, and `DESIGN.md`. Never introduce unapproved features (e.g., student logins, admin panels, complex dashboards, user management).
2. **Zero Speculative Dependencies:**  
   Do not introduce npm packages, Python libraries, or external frameworks without a verified, documented necessity and explicit prior approval.
3. **Avoid Over-Engineering and Premature Abstractions:**  
   Build straightforward, readable, and direct solutions. Avoid multi-layered wrapper classes, deep inheritance hierarchies, or complex micro-frameworks for simple tasks.
4. **No Code Generation During Documentation Phases:**  
   During planning, UX design, or architecture phases, write zero application implementation code.
5. **Implement Only Requested Functionality:**  
   Do not add "nice-to-have" features, decorative flourishes, unprompted settings, or hypothetical future expansions.
6. **Eliminate Redundant & Duplicate Code:**  
   Do not write parallel utility functions or duplicate verification logic. Maintain a single source of truth for validation, scoring, and text heuristics.
7. **No Placeholder or Boilerplate Code:**  
   Never commit empty stub files, dummy classes, or unfinished `TODO` methods without implementation in active phases.
8. **Rigorous Validation & Defensive Error Handling:**  
   Validate all client inputs and server endpoints thoroughly. Never trust client-side data implicitly. Return meaningful, user-friendly error messages on failure.
9. **Never Claim Verification Succeeded Without Evidence:**  
   If an entity is not found or a check is unavailable, report it honestly as `NOT_FOUND_IN_REFERENCE_DATASET` or record it in `unverified_checks`. Never invent verification outcomes or claim hostname syntax proves authenticity.
10. **Strict Privacy & Minimal Data Handling:**  
    * Collect only explicit form inputs needed for assessment. Never solicit passwords, banking credentials, or unnecessary identity documents (Aadhaar, PAN, SSN).
    * Never permanently store recruiter contact information or complete offer text.
    * Initial prototype is strictly JSON without file upload or multipart storage.
    * Do not claim absolute anonymity or complete privacy without an implemented and tested mechanism.
11. **Require Approval for Scope or Architectural Changes:**  
    Never silently modify the tech stack, database schema, or UX flow. Always ask for user confirmation before making architectural deviations.
12. **Minimal Code without Sacrificing Security or Quality:**  
    Keep code minimal, but never sacrifice security, correctness, testability, or readability merely to reduce line count. Avoid AI-generated filler code.

---

## 2. Code Quality & Implementation Standards

* **Python / Flask (Phase 3+):** Follow PEP 8 style guidelines. Include clear docstrings and type hints for core service methods. Keep route controllers thin and business logic inside dedicated services.
* **HTML / CSS / JavaScript (Phase 4+):** Write standard semantic HTML5. Use CSS custom properties from the design system (`#153B67`, `#2785A6`, `#F5F7FA`, `#FFFFFF`). Render untrusted text safely via text-based DOM operations (`textContent`).
* **Tests (Phase 3+):** Write deterministic unit and integration tests using `pytest` covering validation edge cases, risk scoring thresholds, and heuristic text pattern detection. All tests must run offline with hermetic local execution.

---
*End of Document `docs/RULES.md`*
