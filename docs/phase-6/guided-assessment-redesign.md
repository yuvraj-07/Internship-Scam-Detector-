# Stage 6.1 — Guided Assessment Redesign Specification

**Project Name:** Internship Scam Detector

**Document Status:** **IMPLEMENTED AND REVIEWED (STAGE 6.1 & STAGE 6.1.1 COMPLETE; STAGE 6.2 RELEASE CHECKPOINT)**

**Scope Note:** This document defines the guided frontend interaction and layout redesign (Stages 6.1 and 6.1.1). It keeps every backend component strictly frozen, and historical Phase 2 UI specifications remain preserved for traceability of Stage 6.

---

## 1. Objective

Replace the current long, vertically scrolling single-screen form and appended result block with a **guided, step-by-step assessment experience**.

Goals of the redesign:
- Reduce unnecessary vertical scrolling during offer entry.
- Make structured information collection clearer and easier for students.
- Improve hierarchy, legibility, and scannability of the final assessment result screen.

This is strictly a **frontend interaction and presentation redesign**.

---

## 2. Main User Flow

The guided experience consists of **three sequential form steps** followed by a **dedicated result screen**:

### Step 1 — Company & Recruiter Information
Collects organization and contact identifiers:
- `company_name` (**Required**, 2–150 trimmed characters)
- `company_website` (Optional, max 255 trimmed characters; URL/hostname syntax checked)
- `recruiter_name` (Optional, max 100 trimmed characters)
- `recruiter_email` (Optional, max 150 trimmed characters; email syntax checked)

### Step 2 — Internship & Payment Details
Collects role terms, offer communication, and structured risk questions:
- `internship_role` (**Required**, 2–120 trimmed characters)
- `duration` (Optional, max 50 trimmed characters)
- `stipend` (Optional, max 100 trimmed characters)
- `offer_text` (**Required**, 30–10,000 trimmed characters, live character counter)
- `payment_requested` (**Required**, strictly `"yes"` or `"no"`, no preselected default)
- `payment_amount` (**Conditional**, required when `payment_requested == "yes"`, 1–50 trimmed characters)
- `payment_purpose` (**Conditional**, required when `payment_requested == "yes"`, enum: `"registration"`, `"training"`, `"equipment"`, `"certificate"`, `"independent_course"`, `"other"`)
- `payment_purpose_details` (**Conditional & Optional**, available when `payment_requested == "yes"`, max 200 trimmed characters)
- `credentials_requested` (**Required**, `"yes"`, `"no"`, or `"not_sure"`, no preselected default — focused strictly on account passwords, OTPs, net banking credentials, UPI/ATM PINs, and account access codes)
- `personal_documents_requested` (**Required**, `"yes"`, `"no"`, or `"not_sure"`, no preselected default)

**Conditional Payment Rules:**
- Conditional payment fields (`payment_amount`, `payment_purpose`, `payment_purpose_details`) appear **only** when `payment_requested` is `"yes"`.
- When `payment_requested` changes to `"no"`, conditional payment values are cleared immediately in UI state and omitted/excluded from submission so stale values are never sent.

### Step 3 — Review & Generate Assessment
- Displays a clear, readable summary of all entered company, recruiter, internship, offer-text, and questionnaire information (including payment context when `payment_requested == "yes"`).
- Lets the student navigate backwards to Step 1 or Step 2 to edit any answer while preserving all previously entered fields.
- Final submission triggers `POST /api/assess` using the exact validated request schema.

### Final Result — Dedicated Assessment Screen
- On HTTP `200 OK`, switches to a dedicated, focused result view (rather than appending results at the bottom of a long vertically stacked form).
- Includes `"Assess Another Offer"` (full state reset back to Step 1) and `"Print / Save PDF Report"` utilities.

---

## 3. Navigation Behaviour

The step-by-step controller must enforce all of the following rules:

- **Numbered Step Navigation & Progress Indicator:** Clear numbered steps (`1. Company & Recruiter`, `2. Internship & Payment`, `3. Review & Submit`) showing current active step and completed progress.
- **Explicit Navigation Controls:** Visible **Back** and **Continue** buttons (and final **Generate Assessment** / **Check internship credibility** submission action on Step 3).
- **Step-Specific Validation:** Clicking **Continue** validates all fields belonging to the current step before advancing, showing inline error messages and moving focus to the first invalid field if validation fails.
- **Answer Preservation:** Navigating backwards or forwards preserves every typed input, dropdown selection, and radio choice in active JavaScript memory.
- **Neutral Defaults:** Never preselect defaults for `payment_requested`, `credentials_requested`, or `personal_documents_requested`.
- **In-Memory Only State:** Keep all user inputs strictly in JavaScript memory for the current view lifecycle. Do **not** persist submissions in `localStorage`, `sessionStorage`, cookies, or backend databases.
- **Valid Final Submission Gate:** Prevent final API submission unless all required steps and active conditional fields validate cleanly.
- **Duplicate Submission Lock:** Disable submission actions and ignore repeat triggers while a `POST /api/assess` request is in flight.

---

## 4. Result Screen Design

The dedicated result screen must present the backend response clearly, calmly, and accurately without crowding or visual alarmism.

### Visual Hierarchy Order
1. **Assessment Heading** (with evaluated company, role, timestamp, and assessment ID metadata)
2. **Prominent Risk Score** (`0–100` visual readout and meter bar)
3. **Risk Category and Label** (`risk_category` & exact `risk_label` returned by API)
4. **Assessment Summary & Score Disclaimer** (`summary`, conditional `impersonation_notice` when non-null, and `score_disclaimer`)
5. **Warning Indicators** (`warning_indicators` array)
6. **Supporting Evidence and Explanations** (prominently visible inside each warning card — not hidden behind hover tooltips or collapsed accordions)
7. **Verification Pillars** (`verification_pillars`: `company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility`)
8. **Unverified Checks** (`unverified_checks` rendered in a visually and semantically separate section)
9. **Suppressed Indicators** (`suppressed_indicators` disclosure where non-empty)
10. **Recommendations** (`recommendations` actionable next steps)
11. **Actions:** **Print / Save PDF Report** and **Assess Another Offer**

### Warning Cards & Pillars Presentation
- Each entry in `warning_indicators` renders as an individual readable card displaying:
  - Indicator `name` (and `code`)
  - `severity`
  - `score_contribution`
  - `finding_status` (`USER_REPORTED`, `DETECTED_IN_TEXT`, `INDEPENDENTLY_VERIFIED`, `DERIVED_FROM_SUBMITTED_INPUT`) with a plain-language distinction
  - `supporting_evidence`
  - `explanation`
- The four `verification_pillars` keys (`company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility`) remain decoupled from behavioral risk scoring.

### Tone, Colour Restraint & Risk Semantics
- **Restrained Colour Palette:** Light-only theme following approved tokens (`#153B67` navy, `#2785A6` accent blue, `#F5F7FA` base, `#FFFFFF` cards). Never paint the entire result screen red; reserve stronger danger hues (`#C93B2B`) strictly for critical warning badges/accents and high-risk classifications where appropriate.
- **No Binary Verdicts:** Never display `"Valid"` or `"Fake"` verdicts.
- **Preserved Risk Categories:**
  - `0–25`: **Low Concern / Likely Credible**
  - `26–60`: **Potential Concern / Proceed with Caution**
  - `61–100`: **High Risk / Significant Scam Indicators**
- **Mandatory Semantic Clarity:**
  - Always explain that the score is a **heuristic risk index**, not a probability of fraud or proof of a scam.
  - Unverified checks remain separated from `warning_indicators` and contribute **0** risk points.

---

## 5. Strictly Frozen Backend Contract

The following backend elements are **frozen and must not be modified** during Stage 6.1:

- Flask API routes (`app/routes/api.py`)
- Input validator (`app/validators/assessment_validator.py`)
- Risk engine (`app/engine/risk_engine.py`)
- Indicator weights (`app/engine/indicators.py`)
- Indicator detection rules
- Verification service (`app/services/verification_service.py`)
- Company verifier (`app/verifiers/company_verifier.py`)
- Domain verifier (`app/verifiers/domain_verifier.py`)
- Recruiter verifier (`app/verifiers/recruiter_verifier.py`)
- API request schema (all 14 allowed fields and validation constraints)
- API response schema (`UnifiedAssessmentResult.to_dict()`)
- Risk thresholds (`0–25`, `26–60`, `61–100`)
- Deduplication rules (`suppressed_indicators` logic)
- Finding statuses (`USER_REPORTED`, `DETECTED_IN_TEXT`, `INDEPENDENTLY_VERIFIED`, `DERIVED_FROM_SUBMITTED_INPUT`, `UNABLE_TO_ASSESS`)

Requirements on API consumption:
- Submit exclusively to `POST /api/assess` (`Content-Type: application/json`, 1 MB ceiling).
- Use the exact existing field names and response keys (`verification_pillars` with `company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility`).
- Zero new backend endpoints, fields, or scoring logic may be introduced in Stage 6.1.

---

## 6. Accessibility & Responsive Behaviour

All Stage 6 WCAG 2.1 Level AA and responsive commitments apply across both the multi-step wizard and the dedicated result screen:

- Semantic HTML5 landmarks (`<header>`, `<main>`, `<fieldset>`, `<legend>`, `<label>`, heading hierarchy `H1 → H2 → H3 → H4`).
- Complete keyboard navigation (including Back/Continue controls, radio segmented groups, review step links, and focus placement on step changes and validation errors).
- High-visibility `:focus-visible` focus rings (`#2785A6`).
- Explicit labels, `aria-required`, `aria-invalid`, `aria-describedby`, `aria-controls`, and `aria-live` step/loading/result announcements.
- High-contrast text (`>= 4.5:1`), non-color-dependent status glyphs/labels, and `>= 44×44px` interactive touch targets.
- Fluid mobile (`< 768px`), tablet (`768px–1023px`), and desktop (`>= 1024px`) layouts with `16px` mobile inputs, single-column stacking of result cards/pillars on narrow screens, zero horizontal overflow, and clean `@media print` formatting on the result view.

---

## 7. Testing Requirements for Stage 6.1 Implementation

The automated wizard, API contract, clarity refinements, and responsive/accessibility checks executed against the completed implementation:

1. Correct initial step (Step 1 rendered active; Steps 2, 3, and Result hidden).
2. Forward and backward navigation (`Continue` / `Back` transitions).
3. Preservation of answers when navigating backwards and forwards between steps.
4. Step-specific client validation (Step 1 validates company/website/recruiter email before Step 2; Step 2 validates role/offer_text/questionnaires/conditional payment before Step 3).
5. Conditional payment disclosure (`payment_requested == "yes"` reveals fields; `"no"` hides and clears stale values).
6. Correct final JSON payload constructed from cross-step state.
7. No additional, renamed, or missing API request fields.
8. Zero client-side risk scoring (100% reliant on `POST /api/assess` output).
9. Duplicate submission prevention and in-flight loading state.
10. Correct display of all three risk categories (`low`, `potential`, `high`).
11. Readable warning indicator cards with supporting evidence, severity, score contribution, finding status, and explanation.
12. Correct rendering of all four verification pillars (`company_existence`, `website_identity`, `recruiter_identity`, `offer_credibility`).
13. Unverified checks visually and semantically separated from warning indicators.
14. Comprehensive API and network error handling (`400`, `404`, `405`, `413`, `415`, `500`, network failure, malformed JSON/schema) preserving cross-step state.
15. Reset (`Assess Another Offer` returning cleanly to empty Step 1) and Print (`window.print()`) actions.
16. Responsive layout (desktop + mobile) and accessibility (focus management, ARIA attributes, zero horizontal overflow) checks.

---

## 8. Implementation & Review Summary (Stages 6.1–6.2)

- **Stage 6.1 Implemented (`app/templates/index.html`, `app/static/css/styles.css`, `app/static/js/app.js`):** Delivered the 3-step guided assessment flow (`#step-1`, `#step-2`, `#step-3`), in-memory answer preservation, conditional payment clearing, and the dedicated `#assessment-result` screen with the frozen `POST /api/assess` backend contract untouched.
- **Stage 6.1.1 Clarity Refinements:** Added a neutral `#verification-limitations-panel` driven dynamically and without duplication from API verification pillars and `unverified_checks` (hidden cleanly when empty), alongside student-friendly verification status labels (`VERIFICATION_STATUS_LABELS`) that retain technical API codes as secondary `.status-raw-code` transparency badges without mutating raw response data.
- **QA & Release Verification (Stage 6.2):** Full automated pytest suite passed (`563 passed, 0 failed`). The user manually reviewed desktop and mobile layouts in a live browser and reported passing manual results for three controlled risk scenarios (*mandatory upfront payment*, *sensitive credential request*, and *company/recruiter domain mismatch*). Automated Chrome DevTools verification was unavailable on the host (`DevToolsActivePort` missing) and is not claimed.
