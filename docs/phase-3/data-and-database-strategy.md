# Phase 3 — Data & Database Strategy
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-005`  
**Document Status:** Strategy Document Revised — Awaiting Implementation Approval  
**Version:** 1.1.0  
**Target Milestone:** Data Lifecycle & Database Evaluation  

---

## 1. Executive Evaluation: Database Initialization Deferral

A fundamental rule of defensive software engineering is to avoid deploying persistent infrastructure without a clear, active requirement.

### 1.1 Requirements Assessment for Initial Prototype
1. **No User Accounts:** The application does not support user accounts, passwords, login sessions, or student profiles.
2. **No Historical Scans:** The single-page interface does not display past scan logs, user search histories, or saved assessment results.
3. **Stateless Request-Response Cycle:** The student submits offer details, the backend performs in-memory analysis, and the complete assessment payload is returned immediately in the HTTP response.
4. **Data Protection & Privacy Liabilities:** Permanently storing recruiter names, recruiter emails, or full offer descriptions creates unnecessary privacy liabilities without delivering any user-facing utility.

### 1.2 Formal Architectural Decision
> [!IMPORTANT]
> **Approved Decision: Defer SQLite Database Initialization**  
> * The initial working prototype will execute **completely statelessly in-memory**.  
> * SQLite and SQLAlchemy remain declared in the project roadmap as approved technologies, but **no database tables, schemas, or migrations will be initialized or created**.  
> * The application will not create database tables simply because SQLite or SQLAlchemy appears in the stack baseline. Any future persistence requires explicit justification and separate user approval.

---

## 2. Privacy-Conscious Data Lifecycle (Categories A, B, C)

```
[ User Browser ]
       │
       │ HTTP POST (Category A: Data Collected in Request Scope)
       ▼
[ Flask Application Memory (Category B: Data Temporarily Processed) ]
       │
       ├──► 1. Validate payload bounds & sanitize string inputs
       ├──► 2. Run regex heuristics & bounded DNS resolution
       ├──► 3. Calculate Risk Score & assemble JSON response
       │
       ▼ (Category C: Persistent Storage Evaluation)
[ Persistent Storage Action: NONE (Stateless In-Memory Execution) ]
       │
       ▼ HTTP Response (JSON Assessment Payload)
[ User Browser (Render on Single Page / Optional Client-Side Print) ]
```

### 2.1 Category A: Data Collected
* Captured explicitly from form inputs: Company Name, Company Website, Recruiter Name, Recruiter Email, Role, Duration, Stipend, Offer Text, Payment Answers, and Sensitive Credential Answers.
* The system never asks for or accepts student banking passwords, debit card numbers, national identity numbers (Aadhaar, SSN, PAN), or personal login credentials.

### 2.2 Category B: Data Temporarily Processed
* All inputs are held strictly within Python's ephemeral request scope.
* Once the response is serialized and returned to the client, the execution context is destroyed and garbage-collected.

### 2.3 Category C: Data Persistently Stored
* **Zero Application-Level Retention:**
  * Complete submitted offers are **never** written to database tables or local disks.
  * Recruiter names and email addresses are **never** stored permanently.
  * Submitted offer texts are **never** written into server operational logs.
  * File uploads are excluded from initial scope; no temporary or permanent document storage exists.

---

## 3. Operational Logging & Hosting Infrastructure Boundaries

To maintain rigorous transparency, a clear distinction is made between application-level logging and hosting-provider infrastructure:

1. **Application-Level Logging Policy:**
   * *Permitted Entries:* HTTP status codes (e.g., `200`, `400`, `500`), request execution latency (ms), generic error classes (e.g., `DNSResolutionTimeout`), and rate-limiting triggers.
   * *Prohibited Entries:* Form body payloads, user-entered email addresses, company names, or pasted offer text excerpts.
2. **Hosting Infrastructure Boundaries:**
   * The application guarantees zero data retention at the application software layer.
   * However, the system cannot claim "absolute zero network retention" across production infrastructure unless hosting provider logs (e.g., reverse proxy access logs, ingress IP logging) are explicitly configured, audited, and verified in production deployment.

---

## 4. Potential Future Persistence Specification (If Approved)

If the user later approves aggregate logging strictly for academic performance evaluation (e.g., measuring model accuracy or category distributions), any future schema must strictly enforce anonymization:

```sql
-- CONCEPTUAL ONLY - DO NOT INITIALIZE OR EXECUTE IN PROTOTYPE
CREATE TABLE IF NOT EXISTS assessment_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    risk_score INTEGER NOT NULL,
    risk_category TEXT NOT NULL,
    indicators_triggered TEXT, -- JSON array of codes only: ["FEE_UPFRONT_DEMAND"]
    company_listed BOOLEAN,
    recruiter_webmail BOOLEAN,
    execution_time_ms INTEGER
    -- STRICT PROHIBITION: NO recruiter emails, NO company names, NO offer text
);
```

---
*End of Document `docs/phase-3/data-and-database-strategy.md`*
