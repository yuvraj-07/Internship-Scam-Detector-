# Design Specification & UI Guidelines
**Project Name:** Internship Scam Detector  
**Document ID:** `DOC-REF-DESIGN`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Single-Page Application Direction

The application is engineered strictly as a **single-page utility**. All user interactions—from initial landing and form entry to heuristic risk assessment, warning exploration, and report printing—occur on one continuous vertical page without page reloads or multi-route navigation.

**Guiding Design Principle:**  
> **"One page. One purpose. One clear result."**

---

## 2. Approved Page Structure

The page comprises six vertically arranged, visually cohesive regions:

```
+─────────────────────────────────────────────────────────────────────────────+
| A. Minimal Header: Project Wordmark & Academic Prototype Pill Badge         |
+─────────────────────────────────────────────────────────────────────────────+
| B. Short Introduction: "Check an internship before you apply"               |
+─────────────────────────────────────────────────────────────────────────────+
| C. Internship Verification Form (Four Grouped Cards)                        |
|    - Group 1: Company Details (Name*, Website, Recruiter Name, Email)       |
|    - Group 2: Internship Details (Role*, Duration, Stipend, Offer Text*)    |
|    - Group 3: Payment & Suspicious Requests                                 |
|               * Payment requested? (Yes / No — No default)                  |
|               * Credentials requested? (Yes / No / Not sure — No default)   |
|               * Personal documents? (Yes / No / Not sure — No default)      |
|               * Progressive Disclosure: Amount, Purpose & Details (if Yes)  |
|    - Group 4: Optional Supporting Evidence Upload (PDF/Image <= 5MB)        |
+─────────────────────────────────────────────────────────────────────────────+
| D. Primary Action Area:                                                     |
|    - CTA Button ("Check internship credibility")                            |
|    - Clear Form Action Link                                                 |
|    - Accessible Loading Spinner & Status Copy                               |
+─────────────────────────────────────────────────────────────────────────────+
| E. Assessment Result (Renders dynamically below form post-submit)           |
|    - 0–100 Risk Score & Category Banner (Provisional 3-Tier Classification) |
|    - Executive Summary & Company Impersonation Notice                       |
|    - 4 Decoupled Verification Pillars (Company, Website, Recruiter, Offer)  |
|    - Identified Warning Indicators (with trigger, evidence, and rationale)  |
|    - Inconclusive / Unverified Checks Box                                   |
|    - Actionable Precaution Checklist (4 prioritized student steps)          |
|    - Utilities: Print / Save Report | Assess Another Offer                  |
+─────────────────────────────────────────────────────────────────────────────+
| F. Minimal Footer: Educational Disclaimer & Attribution                     |
+─────────────────────────────────────────────────────────────────────────────+
```

---

## 3. Form Layout & Interaction Behavior

### 3.1 Neutral Choice Defaults in Group 3
* **No Preselected Defaults:** Radio button groups for `payment_requested`, `credentials_requested`, and `personal_documents_requested` (replacing retired `sensitive_info_requested`) render with **no default preselection**.
* **Mandatory Explicit Choice:** The user must explicitly choose an option (`Yes` or `No` for `payment_requested`; `Yes`, `No`, or `Not sure` for `credentials_requested` and `personal_documents_requested`). If submitted without a choice, client-side validation blocks submission and highlights the group.
* **Progressive Disclosure:** Conditional fields `payment_amount`, `payment_purpose`, and optional `payment_purpose_details` are hidden by default and expand with a smooth transition ($200\text{ms}$ ease-out) **only** when the user selects `Yes`.

### 3.2 Optional Evidence Upload
* Clearly designated as optional. The form explicitly notes that the primary assessment relies on structured fields and pasted offer text.

---

## 4. Assessment Result Interface

### 4.1 Provisional 3-Tier Risk Categories
The heuristic Risk Score (0–100) maps to three provisional categories:
* **0–25: Low Concern / Likely Credible** (Success Green `#16865B`, bg `#E8F5EE`).
* **26–60: Potential Concern / Proceed with Caution** (Warning Amber `#D99A25`, bg `#FEF7E6`).
* **61–100: High Risk / Significant Scam Indicators** (Restrained Danger Red `#C93B2B`, bg `#FDF0EE`).
* *Provisional Status:* Thresholds are explicitly labeled as provisional and subject to empirical evaluation. The score is a heuristic risk indicator, **not** a mathematical fraud probability.

### 4.2 Decoupled Verification Pillars
Displays four separate status cards:
1. `Company Existence` (Verified / Not Verified / Unable to Check)
2. `Website Identity` (Verified / Potential Concern / Not Verified / Unable to Check)
3. `Recruiter Identity` (Verified / Potential Concern / Not Verified / Unable to Check)
4. `Offer Credibility` (No Warning Found / Potential Concern / Critical Red Flag)

### 4.3 Warning Indicators Architecture
Every detected warning displays:
* Trigger event and severity pill.
* Plain-language rationale ("Why it matters").
* Supporting text excerpt from the user's submission.
* Finding status (Verified, Suspected, or Unverified).
* Check availability status.
* *Double-counting prevention:* Overlapping triggers for the same event are consolidated into a single indicator.

---

## 5. Design System Tokens & Components

### 5.1 Color Palette
* **Primary Navy:** `#153B67` (Headings, primary CTA, active states)
* **Accent Blue:** `#2785A6` (Focus rings, secondary highlights, links)
* **Canvas Background:** `#F5F7FA` (Neutral application canvas)
* **Surface Background:** `#FFFFFF` (Card containers, input fields)
* **Primary Text:** `#26364A` (High-contrast body text, primary labels)
* **Secondary Text:** `#6B7788` (Helper text, metadata, placeholder text)
* **Borders:** `#DDE3EA` (Subtle container lines), `#CBD5E1` (Hover/active borders)
* **Semantic Statuses:** Green (`#16865B`), Amber (`#D99A25`), Danger Red (`#C93B2B`)

### 5.2 Typography & Spacing
* **Font Family:** `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
* **Hierarchy:** H1: 32px (Bold) | H2: 22px (Semi-bold) | H3: 18px (Semi-bold) | Body: 15px (Regular) | Helper: 13px (Regular) | Badge: 12px (Bold Caps)
* **Baseline Grid:** 4px / 8px incremental scale (inputs 44px height, primary button 48px height, container max-width 840px).

---

## 6. Responsive & Accessibility Specifications

* **Responsive Breakpoints:**
  * **Desktop ($\ge 1024\text{px}$):** Centered 840px layout, 2-column input grid, $2 \times 2$ pillar cards.
  * **Tablet ($768\text{px} - 1023\text{px}$):** Centered 720px layout, responsive padding.
  * **Mobile ($< 768\text{px}$):** Single-column vertical stack, full-width inputs ($16\text{px}$ font to prevent iOS zoom), minimum $44 \times 44\text{px}$ touch targets.
* **Accessibility (WCAG 2.1 AA):**
  * All text-to-background contrast ratios $\ge 4.5:1$ (body text is 10.8:1).
  * Semantic HTML landmarks (`<header>`, `<main>`, `<fieldset>`, `<legend>`, `<label>`).
  * Explicit ARIA tags: `aria-required`, `aria-invalid`, `aria-describedby`, and `aria-live` status regions.
  * Full keyboard accessibility with visible focus rings (`:focus-visible`).

---

## 7. Phase 2 Cross-Reference
* Detailed UI/UX Specification: [`docs/phase-2/ui-ux-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/ui-ux-specification.md)
* Text-based Wireframes: [`docs/phase-2/wireframe-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/wireframe-specification.md)
* Comprehensive Form Dictionary: [`docs/phase-2/form-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/form-specification.md)
* Result Interface & Uncertainty: [`docs/phase-2/result-interface-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/result-interface-specification.md)
* Design Tokens & CSS System: [`docs/phase-2/design-system.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/design-system.md)
* Interaction States & Workflows: [`docs/phase-2/interaction-specification.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/interaction-specification.md)
* Responsive & A11y Guidelines: [`docs/phase-2/responsive-and-accessibility.md`](file:///c:/Users/ys424/Downloads/INTERNSHIP%20SCAM%20DETECTOR/docs/phase-2/responsive-and-accessibility.md)

---

## 8. Subsequent Approved Redesign Specification (Stage 6.1)

> [!NOTE]
> The Phase 2 specifications referenced above represent the historical baseline implemented in Stage 6. For the upcoming **Stage 6.1 Guided Assessment Redesign** (three-step guided form and dedicated result screen without modifying the frozen backend API contract), refer to the active frontend interaction specification:  
> [`docs/phase-6/guided-assessment-redesign.md`](phase-6/guided-assessment-redesign.md) *(Approved; Pending Implementation)*

---
*End of Document `docs/DESIGN.md`*
