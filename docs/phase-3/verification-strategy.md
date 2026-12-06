# Phase 3 — Verification Strategy & Data Sources
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-P3-004`  
**Document Status:** Architecture Revised — Awaiting User Review and Approval  
**Version:** 1.2.1  
**Target Milestone:** Verification Feasibility & Data Provider Design  

---

## 1. Verification Strategy Overview

The verification strategy defines realistic, technically sound mechanisms to cross-reference user inputs against verifiable data sources without making false claims or introducing unreliable network dependencies.

### Fundamental Ground Rules:
* **No Speculative or Imaginary APIs:** The application does not claim access to private corporate HR systems, government intelligence databases, or non-public corporate intranets.
* **Realistic Capabilities:** An automated tool can verify that a hostname adheres to basic syntax or that an organization name is present in a curated seed file; it **cannot** verify the physical reality of an unrecorded verbal conversation or private agreement.
* **Decoupled Verification from Risk Scoring:** Verification outcomes report the factual status of checks. A verification check that is unlisted or omitted returns honest statuses without adding arbitrary penalty points to the risk score.

---

## 2. Pillar-by-Pillar Verification Analysis

### 2.1 Pillar 1: Company Reference Lookup (Local Reference Dataset)

#### Technical Implementation:
* **Purpose:** Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset.
* **Data Source:** Curated local reference file: `app/data/known_companies.json`.
* **Nature of Data:** Small, manually curated reference sample of four Indian IT-sector companies. The dataset is non-exhaustive and does not represent overall company legitimacy or scam prevalence.
* **Schema for Seed Entries:**
  ```json
  {
    "company_id": "comp_tcs_001",
    "entity_type": "Company",
    "canonical_name": "Tata Consultancy Services Limited",
    "identifiers": {
      "cin": "L22210MH1995PLC084781"
    },
    "registration_details": {
      "incorporation_year": 1995
    },
    "aliases": [
      {
        "name": "TCS",
        "alias_type": "short_name",
        "source_ids": ["src_tcs_ar_2025_26"]
      }
    ],
    "official_domains": [
      {
        "domain": "tcs.com",
        "published_url": "https://www.tcs.com",
        "designation": "Domain designated as official corporate website in cited company source",
        "source_ids": ["src_tcs_ar_2025_26"]
      }
    ],
    "sources": [
      {
        "source_id": "src_tcs_ar_2025_26",
        "publisher": "Tata Consultancy Services Limited",
        "title": "Integrated Annual Report 2025-26",
        "source_type": "Official annual report",
        "url": "https://www.tcs.com/content/dam/tcs/investor-relations/financial-statements/2025-26/ar/annual-report-2025-2026.pdf",
        "retrieved_on": "2026-11-17",
        "data_as_of": "2026-03-31",
        "supports_fields": [
          "canonical_name",
          "identifiers.cin",
          "registration_details.incorporation_year",
          "official_domains",
          "aliases"
        ]
      }
    ],
    "last_reviewed_on": "2026-11-25"
  }
  ```
* **Serialized Result Contract (`CompanyMatchResult.to_dict()`):**
  ```json
  {
    "status": "LISTED_IN_REFERENCE_DATASET",
    "matched_company_id": "comp_tcs_001",
    "match_type": "canonical",
    "matched_name": "Tata Consultancy Services Limited",
    "company_record": {
      "company_id": "comp_tcs_001",
      "entity_type": "Company",
      "canonical_name": "Tata Consultancy Services Limited",
      "identifiers": { "cin": "L22210MH1995PLC084781" },
      "registration_details": { "incorporation_year": 1995 },
      "aliases": [
        { "name": "TCS", "alias_type": "short_name", "source_ids": ["src_tcs_ar_2025_26"] }
      ],
      "official_domains": [
        {
          "domain": "tcs.com",
          "published_url": "https://www.tcs.com",
          "designation": "Domain designated as official corporate website in cited company source",
          "source_ids": ["src_tcs_ar_2025_26"]
        }
      ],
      "sources": [ "..." ],
      "last_reviewed_on": "2026-11-25"
    },
    "sources": [ "..." ],
    "explanation": "Company name 'Tata Consultancy Services Limited' matched an entry in the local reference dataset (comp_tcs_001). Note: A reference dataset match indicates only that this name appears in the local reference catalog; it does NOT establish legal legitimacy, domain ownership, current operations, recruiter authorization, or internship authenticity."
  }
  ```
* **Honest Result Terminology:**
  * `LISTED_IN_REFERENCE_DATASET` — Submitted company name exactly matches a canonical name or documented alias in the local reference dataset.
  * `NOT_FOUND_IN_REFERENCE_DATASET` — Valid, non-empty company name is not present in the curated catalog.
  * `UNABLE_TO_DETERMINE` — Company name was missing, `None`, empty, whitespace-only, or an invalid type, or the reference dataset was unavailable/invalid.
* **Strict Limitations:**
  * Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset. It does **not** establish legal legitimacy, domain ownership, current operations, recruiter authorization, endorsement, or internship authenticity.
  * An unknown company not found in the local catalog is **not** classified as fraudulent and incurs **zero risk score penalty**.

---

### 2.2 Pillar 2: Website & Domain Identity Verification

#### Scope of Initial Check: Hostname Syntax Validation & Domain Extraction
Live DNS resolution and external network checks are formally excluded from the initial prototype. The initial website check implements strictly local, deterministic, and hermetic evaluation:
* **Hostname Syntax Validation:** Verifies that the submitted string conforms to standard hostname structure (allowed alphanumeric characters `[a-zA-Z0-9-]`, dot-separated labels, valid label lengths $1 \le \text{length} \le 63$, and total length $\le 253$ characters).
* **Domain Extraction:** Safely parses the hostname from `company_website` (handling protocols `http://`, `https://`, paths, and ports).
* **Domain Relationship Cross-Check:** Extracts the recruiter email domain and evaluates structural alignment with the company website domain.

#### Critical Boundaries & What Syntax Validation Does NOT Prove:
> [!IMPORTANT]
> Hostname syntax validation and domain extraction verify only structural formatting. They do **NOT** establish:
> 1. That the domain has a valid public suffix (no external PSL dependency is introduced).
> 2. That the domain is registered in DNS or points to an active website.
> 3. That the submitted website belongs to or is operated by the named company.
> 4. That the website content is authentic or free of phishing materials.
> 
> Therefore, **Website Authenticity** is permanently reported as **`Not Verified`**.

#### Multi-Dimensional Statuses:
* **`domain_syntax`:** `Valid` | `Invalid` | `Not Provided`.
* **`domain_relationship`:** `Available` | `Not Available` | `Not Applicable`.
* **`website_authenticity`:** `Not Verified` (Permanently declared).

#### Strict Limitations & Prohibitions:
* **No Live DNS Queries:** No UDP/TCP DNS queries are performed in the initial prototype.
* **No Arbitrary HTTP Fetching or Crawling:** The backend does **not** make outbound HTTP/HTTPS requests, does not download page content, and does not crawl websites.
* **No TLS Certificate Validation:** Outbound HTTPS handshakes to arbitrary URLs are prohibited.

---

### 2.3 Pillar 3: Recruiter Affiliation & Email Verification

#### Technical Implementation:
* **Email Syntax Validation:** Validates standard RFC 5322 email syntax.
* **Domain Extraction:** Extracts the domain portion of `recruiter_email`.
* **Public Webmail Classification:** Compares domain against a curated list of recognized free webmail providers (`gmail.com`, `yahoo.com`, `outlook.com`, `hotmail.com`, `proton.me`, `icloud.com`).
* **Domain Cross-Comparison:** Compares recruiter email domain against the domain extracted from `company_website`.

#### Precedence & Cautious Interpretations:
* **Public Webmail Precedence:** If recruiter domain is a public webmail service (e.g. Gmail), emit `RECRUITER_PUBLIC_WEBMAIL` (+15, `finding_status: "INDEPENDENTLY_VERIFIED"`) and **suppress** `DOMAIN_MISMATCH`. Emitting both would double-penalize the single observation that the recruiter uses Gmail. Here, `INDEPENDENTLY_VERIFIED` verifies **only** the email-provider classification against the local curated public-webmail reference list — it does **not** verify recruiter identity, employment, authorization to represent the company, or internship authenticity.
* **Corporate Domain Alignment:** *"Corporate domain matches website. (Note: Domain alignment reflects matching domain names, not authenticated employment)."*
* **Corporate Domain Mismatch:** *"Potential mismatch observed between recruiter email domain and submitted website. (Not proof of impersonation)."*
* **Missing Recruiter Email:** *"Unable to assess."*

---

### 2.4 Pillar 4: Offer Credibility & Pattern Heuristics

#### Technical Implementation:
* **Rule-Based Pattern Matcher:** Analyzes submitted `offer_text` using deterministic regular expressions and keyword taxonomies targeting common recruitment fraud patterns.
* **Narrowed Credential Scope:** Explicitly isolates account passwords, OTPs, net banking logins, and blank cheques. Ordinary onboarding documents (resumes, college IDs, transcripts, PAN/Aadhaar copies for payroll) are categorized as standard onboarding documents with **0 penalty points**.

#### Standardized Finding Status Taxonomy:
1. **`USER_REPORTED`:** Sourced directly from explicit structured user selections (e.g. `payment_requested == "yes"`).  
   *Notice:* Structured answers are self-reported by the student, NOT independently verified facts.
2. **`DETECTED_IN_TEXT`:** Sourced from regex pattern matches in `offer_text`. Treated as a heuristic detection.
3. **`INDEPENDENTLY_VERIFIED`:** Verified against a local curated reference dataset or provider list (e.g., `known_companies.json`, or classifying a recruiter email domain against the curated public-webmail reference list for `RECRUITER_PUBLIC_WEBMAIL`, which verifies only the email-provider classification and not recruiter identity, employment, authorization, or internship authenticity).
4. **`UNABLE_TO_ASSESS`:** Assigned exclusively to inconclusive or omitted checks inside `unverified_checks` or pillar status cards.

---

## 3. Verification Provider Summary Matrix

| Verification Pillar | Prototype Implementation | Primary Source | Dependencies | Network Dependency | Fallback Mode |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Company Existence** | Determines whether the submitted company name exactly matches a documented entry in the local Indian company reference dataset | Local `known_companies.json` | Python `json` | None (Local file) | Returns `NOT_FOUND_IN_REFERENCE_DATASET` (0 pts) or `UNABLE_TO_DETERMINE` on missing input |
| **2. Website Identity** | Hostname Syntax Check & Domain Extraction | In-memory regex logic | Standard library | None (Local execution) | Returns `domain_syntax: Invalid` |
| **3. Recruiter Identity** | Domain Cross-Comparison & Webmail Classifier | In-memory string logic | Standard library | None (Local execution) | Returns `Unable to assess` if omitted (0 pts) |
| **4. Offer Credibility** | Deterministic Regex & Pattern Matcher | In-memory pattern catalog | Python `re` | None (Local execution) | Returns `No Warning Found` |

---
*End of Document `docs/phase-3/verification-strategy.md`*
