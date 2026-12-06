# Stage 5.1 — API Contract & Documentation Consistency Audit
**Project:** Internship Scam Detector  
**Date:** 2026-11-29  
**Mode:** Read-only audit — no code or documentation changes made  
**Test baseline:** 555 passing tests (confirmed before and after audit)

---

## Check 1 — Assessment Response Field Names

### Source of truth: `app/services/verification_service.py` → `UnifiedAssessmentResult.to_dict()`

**Top-level pillar key: `verification_pillars`** ✅ (not `pillars`)

**Complete `to_dict()` output — 13 top-level keys (exact order):**

| # | Field Name | Type |
|---|---|---|
| 1 | `assessment_id` | `str` (UUID4) |
| 2 | `timestamp` | `str` (ISO 8601 UTC, format `%Y-%m-%dT%H:%M:%SZ`) |
| 3 | `risk_score` | `int` |
| 4 | `risk_category` | `str` |
| 5 | `risk_label` | `str` |
| 6 | `summary` | `str` |
| 7 | `impersonation_notice` | `str \| null` |
| 8 | `score_disclaimer` | `str` |
| 9 | `verification_pillars` | `object` |
| 10 | `warning_indicators` | `array` |
| 11 | `unverified_checks` | `array` |
| 12 | `suppressed_indicators` | `array` |
| 13 | `recommendations` | `array[str]` |

**Four nested pillar keys inside `verification_pillars`:**

| Pillar Key | Nested Fields |
|---|---|
| `company_existence` | `status`, `source`, `matched_company_id`, `match_type`, `matched_name`, `official_domains`, `sources`, `details` |
| `website_identity` | `domain_syntax`, `hostname`, `domain_relationship`, `website_authenticity`, `details` |
| `recruiter_identity` | `email_syntax`, `email_domain`, `provider_classification`, `domain_relationship`, `domain_comparison`, `explanations`, `details` |
| `offer_credibility` | `status`, `details` |

**Test assertion confirmation (`tests/test_api_assess.py`):**
- `data["verification_pillars"]["company_existence"]["status"]` ✅
- `data["verification_pillars"]["website_identity"]["website_authenticity"]` ✅
- `data["verification_pillars"]["offer_credibility"]["status"]` ✅
- Full 13-key set asserted via `set(data.keys()) == expected_keys` in `test_assess_valid_complete_request_returns_200` ✅

---

## Check 2 — API Specification File Locations

### All markdown files found:

```
docs/ARCHITECTURE.md
docs/DESIGN.md
docs/MEMORY.md
docs/phase-3-audit.md
docs/PRD.md
docs/RULES.md
docs/TASKS.md
docs/phase-2/design-system.md
docs/phase-2/form-specification.md
docs/phase-2/interaction-specification.md
docs/phase-2/phase-2-review-summary.md
docs/phase-2/responsive-and-accessibility.md
docs/phase-2/result-interface-specification.md   ← Phase 2 UI spec
docs/phase-2/ui-ux-specification.md
docs/phase-2/wireframe-specification.md
docs/phase-3/api-specification.md                ← PRIMARY API CONTRACT
docs/phase-3/backend-architecture.md
docs/phase-3/data-and-database-strategy.md
docs/phase-3/phase-3-review-summary.md
docs/phase-3/risk-engine-specification.md
docs/phase-3/security-specification.md
docs/phase-3/testing-strategy.md
docs/phase-3/verification-strategy.md
```

**Authoritative API specification:** `docs/phase-3/api-specification.md` (`DOC-P3-002`, Version 1.2.1)

**`docs/phase-2/result-interface-specification.md`** is a UI/scoring principles document from Phase 2, covering the risk score taxonomy and color palette for the frontend. It does **not** specify API endpoint contracts, request/response schemas, or HTTP status codes. There is **no conflict** — these two documents cover different concerns and do not duplicate the endpoint contract.

---

## Check 3 — Inconsistencies Found

### 3.1 `domain_relationship` values in doc spec vs. implementation ⚠️

The doc (`api-specification.md` §2.5) lists these `domain_relationship` allowed values:

```
"STRUCTURALLY_RELATED" | "POTENTIAL_MISMATCH" | "SUPPRESSED_BY_PUBLIC_WEBMAIL" | "NOT_COMPARABLE" | "UNABLE_TO_DETERMINE"
```

The actual implementation constants in `app/verifiers/recruiter_verifier.py`:

```python
DOMAIN_RELATIONSHIP_RELATED             = "STRUCTURALLY_RELATED"
DOMAIN_RELATIONSHIP_MISMATCH            = "POTENTIAL_MISMATCH"
DOMAIN_RELATIONSHIP_SUPPRESSED_WEBMAIL  = "SUPPRESSED_BY_PUBLIC_WEBMAIL"
DOMAIN_RELATIONSHIP_NOT_COMPARABLE      = "NOT_COMPARABLE"
DOMAIN_RELATIONSHIP_UNABLE_TO_DETERMINE = "UNABLE_TO_DETERMINE"
```

✅ **These match exactly.** No inconsistency.

### 3.2 Example response JSON in `api-specification.md` §2.3 ✅ (CONSISTENT)

The example response in the doc uses:
- `"verification_pillars"` ✅
- `"company_existence"` / `"website_identity"` / `"recruiter_identity"` / `"offer_credibility"` ✅
- `"domain_syntax": "VALID"` (uppercase constant) ✅
- `"website_authenticity": "NOT_VERIFIED"` (uppercase constant) ✅
- `"provider_classification": "LISTED_PUBLIC_WEBMAIL"` ✅
- `"status": "ok"` for health ✅

The doc was updated during Stage 5 and **all field names and constant casing match the implementation**. The previous concern about capitalized values (`"Valid"`) is resolved — the current doc uses `"VALID"` in uppercase.

### 3.3 `GET /api/health` response ✅ (CONSISTENT)

Doc (§4): `{"status": "ok"}`  
Implementation: `return jsonify({"status": "ok"}), 200`  
Test: `assert health_resp.get_json() == {"status": "ok"}` ✅

### 3.4 `unverified_checks` status values — minor spec vs. implementation gap ⚠️

The doc (§2.6) lists allowed `status` values as:  
`"UNAVAILABLE"` | `"NOT_APPLICABLE"` | `"NOT_PROVIDED"`

The implementation also emits `"UNABLE_TO_ASSESS"` and `"INCONCLUSIVE"` (defined in `_STATUS_PRIORITY` in `verification_service.py`). These additional statuses appear in the deduplication/priority logic and are emitted for invalid website syntax checks.

> [!WARNING]
> `"NOT_APPLICABLE"` is listed in the doc but not produced by the current implementation.  
> `"UNABLE_TO_ASSESS"` and `"INCONCLUSIVE"` are produced by the implementation but not listed in the doc.  
> This is a **documentation gap**, not a code defect. Tests pass against actual implementation values.

### 3.5 `offer_credibility.status` values — not documented in pillar spec ⚠️

Section 2.5 documents `offer_credibility.status` as:  
`"Critical Red Flag"` | `"Potential Concern"` | `"No Red Flags Detected"`

These match the implementation exactly. However, these mixed-case human-readable string literals are inconsistent with the all-uppercase constant style used by all other pillar status fields (e.g., `"LISTED_IN_REFERENCE_DATASET"`, `"VALID"`, `"NOT_VERIFIED"`). This is a deliberate design choice that is correctly documented.

---

## Check 4 — Frontend Integration Contract (Complete)

### Endpoint
| Property | Value |
|---|---|
| URL | `POST /api/assess` |
| Content-Type | `application/json` (required; `415` if wrong) |
| Max payload | `1,048,576 bytes` (`413` if exceeded) |
| Auth | None |
| Cookies/sessions | None |

### Request Fields

**Required:**

| Field | Type | Constraint |
|---|---|---|
| `company_name` | string | 2–150 trimmed chars |
| `internship_role` | string | 2–120 trimmed chars |
| `offer_text` | string | 30–10,000 trimmed chars |
| `payment_requested` | `"yes"` or `"no"` | Strict enum; `"not_sure"` rejected |
| `credentials_requested` | `"yes"`, `"no"`, or `"not_sure"` | Strict enum |
| `personal_documents_requested` | `"yes"`, `"no"`, or `"not_sure"` | Strict enum |

**Optional:**

| Field | Type | Constraint |
|---|---|---|
| `company_website` | string or null | Max 255 trimmed chars; HTTP/HTTPS URL or hostname |
| `recruiter_name` | string or null | Max 100 trimmed chars |
| `recruiter_email` | string or null | Max 150 trimmed chars; local syntax check |
| `duration` | string or null | Max 50 trimmed chars |
| `stipend` | string or null | Max 100 trimmed chars |

**Conditional (only when `payment_requested == "yes"`):**

| Field | Type | Constraint |
|---|---|---|
| `payment_amount` | string | Required; 1–50 trimmed chars |
| `payment_purpose` | string | Required; one of: `"registration"`, `"training"`, `"equipment"`, `"certificate"`, `"independent_course"`, `"other"` |
| `payment_purpose_details` | string or null | Optional; max 200 trimmed chars |

> [!IMPORTANT]
> `payment_amount`, `payment_purpose`, and `payment_purpose_details` **must be omitted or null** when `payment_requested == "no"`. Non-null stale values are rejected with `400 validation_error`.

**Retired/unknown fields** are rejected: `internship_duration`, `stipend_info`, `sensitive_info_requested`, `payment_required_for_opportunity`, or any undocumented key → `400 validation_error`.

### Success Response: `200 OK`

```json
{
  "assessment_id": "<uuid4>",
  "timestamp": "<YYYY-MM-DDTHH:MM:SSZ>",
  "risk_score": 0,
  "risk_category": "low",
  "risk_label": "Low Concern / Likely Credible",
  "summary": "...",
  "impersonation_notice": null,
  "score_disclaimer": "...",
  "verification_pillars": {
    "company_existence": {
      "status": "LISTED_IN_REFERENCE_DATASET | NOT_FOUND_IN_REFERENCE_DATASET | UNABLE_TO_DETERMINE",
      "source": "...",
      "matched_company_id": "<string> | null",
      "match_type": "canonical | alias | null",
      "matched_name": "<string> | null",
      "official_domains": [ { "domain": "...", "published_url": "...", "designation": "...", "source_ids": [...] } ],
      "sources": [...],
      "details": "..."
    },
    "website_identity": {
      "domain_syntax": "VALID | INVALID | NOT_PROVIDED | UNAVAILABLE",
      "hostname": "<string> | null",
      "domain_relationship": "STRUCTURALLY_RELATED | POTENTIAL_MISMATCH | SUPPRESSED_BY_PUBLIC_WEBMAIL | NOT_COMPARABLE | UNABLE_TO_DETERMINE",
      "website_authenticity": "NOT_VERIFIED",
      "details": "..."
    },
    "recruiter_identity": {
      "email_syntax": "VALID | INVALID | NOT_PROVIDED",
      "email_domain": "<string> | null",
      "provider_classification": "LISTED_PUBLIC_WEBMAIL | NOT_LISTED_IN_REFERENCE_DATASET | NOT_PROVIDED | UNABLE_TO_DETERMINE",
      "domain_relationship": "STRUCTURALLY_RELATED | POTENTIAL_MISMATCH | SUPPRESSED_BY_PUBLIC_WEBMAIL | NOT_COMPARABLE | UNABLE_TO_DETERMINE",
      "domain_comparison": "Corporate domain alignment observed | Domain mismatch observed | Public webmail provider | Unable to assess",
      "explanations": { "provider_classification": "...", "domain_comparison": "..." },
      "details": "..."
    },
    "offer_credibility": {
      "status": "Critical Red Flag | Potential Concern | No Red Flags Detected",
      "details": "..."
    }
  },
  "warning_indicators": [
    {
      "code": "FEE_UPFRONT_DEMAND | SENSITIVE_CREDENTIALS | SENSITIVE_INFO_TEXT | FEE_SUSPECTED_TEXT | RECRUITER_PUBLIC_WEBMAIL | DOMAIN_MISMATCH",
      "name": "...",
      "severity": "Critical | Moderate | Weak",
      "score_contribution": 65,
      "finding_status": "USER_REPORTED | DETECTED_IN_TEXT | INDEPENDENTLY_VERIFIED | DERIVED_FROM_SUBMITTED_INPUT",
      "supporting_evidence": "...",
      "explanation": "...",
      "check_availability": "AVAILABLE"
    }
  ],
  "unverified_checks": [
    {
      "check": "<identifier>",
      "status": "UNAVAILABLE | NOT_PROVIDED | UNABLE_TO_ASSESS | INCONCLUSIVE",
      "reason": "..."
    }
  ],
  "suppressed_indicators": [
    {
      "code": "...",
      "reason": "..."
    }
  ],
  "recommendations": ["...", "..."]
}
```

### Error Responses

| HTTP | `error.code` | Trigger |
|---|---|---|
| `400` | `invalid_json` | Missing body, empty body, bad UTF-8, malformed JSON |
| `400` | `validation_error` | Schema violation, unknown field, constraint breach, conditional field error; includes `field_errors` object |
| `404` | `not_found` | Unknown route |
| `405` | `method_not_allowed` | Wrong HTTP method |
| `413` | `request_entity_too_large` | Body > 1,048,576 bytes |
| `415` | `unsupported_media_type` | Content-Type ≠ application/json |
| `500` | `internal_server_error` | Unhandled backend exception |

**Error envelope (all errors):**
```json
{ "error": { "code": "...", "message": "...", "field_errors": { "field": "msg" } } }
```
(`field_errors` only present on `validation_error`)

---

## Verdict

| Check | Status | Notes |
|---|---|---|
| Pillar key is `verification_pillars` | ✅ Confirmed | Not `pillars` |
| All 4 nested pillar keys confirmed | ✅ Confirmed | `company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility` |
| All 13 top-level response keys confirmed | ✅ Confirmed | Tests assert exact key set |
| Authoritative API spec identified | ✅ | `docs/phase-3/api-specification.md` |
| No duplicate/conflicting endpoint contract | ✅ | Phase 2 doc covers UI concerns only |
| Health endpoint `{"status": "ok"}` | ✅ Consistent | Doc, code, and tests agree |
| `domain_relationship` constant values | ✅ Consistent | Doc and implementation agree exactly |
| `unverified_checks.status` extra values | ⚠️ Doc gap | `"UNABLE_TO_ASSESS"` / `"INCONCLUSIVE"` produced by code but not listed in doc §2.6 |

### Recommendation: **Stage 5 is approved to proceed to frontend implementation.**

The only finding requiring attention is a minor **documentation gap** in `api-specification.md §2.6` — the `unverified_checks` status table is missing `"UNABLE_TO_ASSESS"` and `"INCONCLUSIVE"` as allowed values. This does **not** affect any backend logic, tests, or the frontend integration contract (the frontend should treat the `status` field as informational text, not an enum switch).

This gap can be corrected as a quick targeted doc edit either now or during the Stage 6 frontend documentation review. It does **not** block Stage 6.

---
*End of Stage 5.1 Audit Report*
