# Internship Scam Detector

An explainable, privacy-conscious web utility (academic prototype) designed to help students evaluate internship offers and recruitment messages for warning indicators, verification boundaries, and practical due-diligence steps.

> **Important Screening Notice:** Internship Scam Detector is an educational prototype designed to support informed assessment. It does **not** certify employer legitimacy, verify legal registration live, inspect remote websites, or issue definitive verdicts that an offer is "Valid" or "Fraudulent." A heuristic risk score of `0` means no defined warning indicators were triggered; it is **not** a guarantee of authenticity.

---

## Core Capabilities

Implemented backend and single-page frontend capabilities:

- **Company Reference Dataset Matching:** Exact normalized lookup against a small, source-backed curated catalog of Indian IT companies (`app/data/known_companies.json`), distinguishing listed matches from missing entries and unavailable datasets without discounting behavioral risk scores.
- **Website Domain Syntax Checking:** Local RFC-aligned hostname extraction and syntax validation for submitted company websites without outbound network requests, explicitly marking website ownership and authenticity as `NOT_VERIFIED`.
- **Recruiter Email Classification:** Local email syntax parsing and classification against a curated reference dataset of public email providers (`app/data/public_email_domains.json`) such as Gmail, Outlook/Hotmail/Live/MSN, Yahoo Mail, and Proton Mail.
- **Company Website & Recruiter Domain Comparison:** Structural DNS-label parent/child comparison between submitted company website and custom recruiter email domains, with public-webmail precedence suppressing double penalties (`DOMAIN_MISMATCH` suppressed when `RECRUITER_PUBLIC_WEBMAIL` applies).
- **Structured Payment-Request Assessment:** Progressive disclosure form and validation for explicit payment demands (`yes`/`no`), requested amount, structured payment purpose category, and optional details (`FEE_UPFRONT_DEMAND`).
- **Sensitive Credential Request Assessment:** Independent tracking of requests for account passwords, SMS/email OTPs, net banking credentials, UPI/ATM PINs, or access codes (`credentials_requested` → `SENSITIVE_CREDENTIALS`) separate from ordinary onboarding documentation (`personal_documents_requested`, 0 penalty points).
- **Offer-Text Warning Detection:** Deterministic heuristic pattern matching for fee demands (`FEE_SUSPECTED_TEXT`), credential requests (`SENSITIVE_INFO_TEXT`), direct selection without interviews (`NO_INTERVIEW_OFFER`), coercive urgency (`HIGH_PRESSURE_URGENCY`), and disproportionate guaranteed stipends (`UNREALISTIC_STIPEND`), with conservative event-based deduplication.
- **Heuristic Risk Scoring:** Additive `0–100` heuristic risk index mapped to three tiers:
  - `0–25`: **Low Concern / Likely Credible**
  - `26–60`: **Potential Concern / Proceed with Caution**
  - `61–100`: **High Risk / Significant Scam Indicators**
- **Evidence-Backed Findings & Deduplication:** Standardized 8-field indicator cards showing severity, point contribution, finding attribution (`USER_REPORTED`, `DETECTED_IN_TEXT`, `INDEPENDENTLY_VERIFIED`, `DERIVED_FROM_SUBMITTED_INPUT`), supporting evidence snippets, explanations, and consolidated `suppressed_indicators`.
- **Verification Pillars:** Four independent breakdown cards returned under `verification_pillars` (`company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility`).
- **Unverified-Check Handling:** Missing, uncertain (`not_sure`), invalid-syntax, and offline-unavailable checks isolated cleanly in `unverified_checks` with zero risk-score penalty.
- **Practical Recommendations & Printable View:** Prioritized safety action checklist and print-friendly stylesheet (`@media print`).

---

## Technology Stack

Verified against [`requirements.txt`](requirements.txt) and [`requirements-dev.txt`](requirements-dev.txt):

- **Backend:** Python (3.10+ compatible; developed on Python 3.14) with **Flask `3.1.3`**
- **Frontend:** Semantic HTML5, Vanilla CSS, Vanilla JavaScript (ES6+) — no external frontend frameworks or CDNs
- **Data Storage:** In-memory stateless execution with local JSON curated seed files (database persistence deferred)
- **Testing:** **pytest `9.2.0`** (Python unit/API/integration tests) and Node.js built-in ES module runner (`tests/test_frontend_js.py` executing `tests/js/frontend.test.mjs`)

---

## Project Structure

```text
INTERNSHIP SCAM DETECTOR/
├── app/
│   ├── __init__.py                 # Flask application factory and JSON error handlers
│   ├── config.py                   # App configuration (1 MB MAX_CONTENT_LENGTH)
│   ├── data/
│   │   ├── known_companies.json    # Curated Indian company reference sample (4 entries)
│   │   └── public_email_domains.json # Curated public webmail reference list (4 providers, 13 domains)
│   ├── engine/
│   │   ├── indicators.py           # 8-field indicator schema and definitions
│   │   └── risk_engine.py          # Deterministic scoring, text heuristics, and deduplication
│   ├── routes/
│   │   ├── api.py                  # POST /api/assess and GET /api/health
│   │   └── web.py                  # GET / serving single-page HTML interface
│   ├── services/
│   │   └── verification_service.py # Unified verifier + RiskEngine aggregation service
│   ├── validators/
│   │   └── assessment_validator.py # Strict JSON payload allowlist and field validation
│   ├── verifiers/
│   │   ├── company_verifier.py     # Local company reference matching
│   │   ├── domain_verifier.py      # Offline website hostname syntax extractor
│   │   └── recruiter_verifier.py   # Offline recruiter email & domain relationship verifier
│   ├── templates/
│   │   └── index.html              # Single-page 3-step wizard & dedicated result screen UI
│   └── static/
│       ├── css/styles.css          # Design system tokens, wizard/result styles, responsive layout, @media print
│       └── js/app.js               # In-memory wizard validation, clarity helpers, /api/assess client
├── docs/                           # Architecture, PRDs, Phase 2/3/6 specs, PROJECT-STATUS.md
├── summary/                        # Stage completion and audit reports
├── tests/                          # Automated backend, API, HTML/CSS, and JS DOM tests
├── requirements.txt                # Runtime dependency (Flask==3.1.3)
├── requirements-dev.txt            # Development/test dependencies (Flask + pytest==9.2.0)
└── wsgi.py                         # WSGI entry point (127.0.0.1:5000)
```

---

## Local Setup

### Prerequisites

- Python `3.10+`
- Node.js (used by `tests/test_frontend_js.py` to execute the browser script test harness)

### Installation & Startup

1. **Create and activate a virtual environment:**

   On Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   On macOS/Linux:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install runtime and test dependencies:**

   ```bash
   pip install -r requirements-dev.txt
   ```
   *(Use `pip install -r requirements.txt` for Flask runtime only.)*

3. **Start the Flask application:**

   ```bash
   python wsgi.py
   ```
   Or using the Flask CLI:
   ```bash
   flask --app wsgi run --host 127.0.0.1 --port 5000
   ```

4. **Open locally:**

   - Web interface: `http://127.0.0.1:5000`
   - Health check endpoint: `http://127.0.0.1:5000/api/health` (`{"status": "ok"}`)
   - Assessment endpoint: `POST http://127.0.0.1:5000/api/assess` (`Content-Type: application/json`)

5. **Run the automated test suite:**

   ```bash
   .\.venv\Scripts\python.exe -m pytest -q
   ```
   *(Or `pytest -q` when the virtual environment is activated.)*

---

## Current Limitations

- No authentication, login, or user accounts.
- No persistent assessment history or saved reports.
- No database-backed storage (SQLite initialization is formally deferred).
- No file uploads or OCR document parsing (`POST /api/assess` accepts strictly structured JSON payloads up to `1 MB`).
- No external website crawling or HTML scraping.
- No live DNS, WHOIS, TLS, or MX/SMTP network verification (zero outbound socket calls).
- No definitive fraud determination — the `0–100` score is a transparent heuristic index, not a statistical probability or legal certification.
- Limited manually curated starter datasets (`known_companies.json` holds 4 company records; `public_email_domains.json` holds 4 public webmail providers across 13 documented domains).

---

## Development Status

- **Completed Backend & Guided Frontend Release Baseline (Stages 1–6.2):** Stages 1 through 6.2 — including the Flask foundation, strict JSON validator, deterministic risk engine, offline reference/domain/recruiter verifiers, `POST /api/assess` API, three-step guided assessment wizard (**Stage 6.1**), dedicated result screen with dynamic Verification Limitations panel and student-friendly status labels (**Stage 6.1.1**), and release QA & documentation (**Stage 6.2**) — are implemented and verified (`563 passed, 0 failed`).
- **Verification Scope:** The automated `pytest` and Node DOM suite verified all routes, validators, scoring rules, verification pillars, and wizard state transitions against the strictly frozen backend API contract ([`docs/phase-6/guided-assessment-redesign.md`](docs/phase-6/guided-assessment-redesign.md)). Desktop and mobile layouts plus three controlled risk scenarios (mandatory upfront payment, sensitive credential request, and company/recruiter domain mismatch) were reviewed manually by the user in a browser and reported as accepted/passed; automated Chrome DevTools inspection was not available on the host. Full details are recorded in [`docs/PROJECT-STATUS.md`](docs/PROJECT-STATUS.md).
- **Pending Academic Work:** Offline evaluation metrics compilation and final academic project documentation (**Phase 6**) remain open future tasks.
