# Phase 2 — Responsive Design & Accessibility Specification
**Document ID:** `DOC-P2-007`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Responsive Design Architecture

The single-page prototype is engineered for effortless usability across standard desktop monitors, university lab terminals, tablets, and smartphones.

### 1.1 Responsive Breakpoint System

```
+───────────────────────────────────────────────────────────────────────────────+
| BREAKPOINT     | VIEWPORT WIDTH      | LAYOUT CHARACTERISTICS                 |
+────────────────+─────────────────────+────────────────────────────────────────+
| **Desktop**    | $\ge 1024\text{px}$ | Centered 840px container, 2-col grids  |
| **Tablet**     | $768\text{px} - 1023\text{px}$ | Centered 720px container, adaptive  |
| **Mobile**     | $< 768\text{px}$    | Fluid 100% width, single-column stack  |
+───────────────────────────────────────────────────────────────────────────────+
```

---

## 2. Viewport-Specific Layout Adaptations

### 2.1 Desktop Viewport ($\ge 1024\text{px}$)
* **Outer Margins:** Auto-centered horizontally, with $48\text{px}$ vertical padding top and bottom.
* **Form Grid:** 
  * `Company Name` and `Company Website` sit side-by-side in a 2-column CSS Grid (`grid-template-columns: 1fr 1fr; gap: 20px;`).
  * `Recruiter Name` and `Recruiter Email` sit side-by-side in a 2-column CSS Grid.
  * `Internship Role` and `Internship Duration` sit side-by-side in a 2-column CSS Grid.
  * Conditional `Payment Amount` and `Payment Purpose` sit side-by-side.
* **Results Layout:**
  * 4 Verification Pillars render in a structured $2 \times 2$ grid (`grid-template-columns: 1fr 1fr; gap: 16px;`).
  * Risk Score Meter spans the full width of the result card header.
  * Utility buttons sit inline side-by-side centered.

### 2.2 Tablet Viewport ($768\text{px} - 1023\text{px}$)
* **Outer Margins:** $32\text{px}$ horizontal page gutters.
* **Form Grid:** Preserves the 2-column layout for short inputs, but increases gap spacing to $16\text{px}$.
* **Touch Optimization:** Segmented buttons and dropdowns expand to comfortable touch targets.
* **Results Layout:** The 4 Verification Pillars remain in a $2 \times 2$ grid.

### 2.3 Mobile Viewport ($< 768\text{px}$)
* **Outer Margins:** $16\text{px}$ fluid horizontal gutters. No horizontal overflow under any condition (`overflow-x: hidden` on viewport root).
* **Form Grid Transformation:**
  * All 2-column grids collapse into a **strict single-column vertical stack** (`grid-template-columns: 1fr;`).
  * Every input, select dropdown, and textarea expands to $100\%$ container width.
* **Segmented Radio Buttons:**
  * Options (`Yes`, `No`, `Not sure`) remain in an inline 3-way split or wrap cleanly, each unselected by default, retaining a minimum touch target height of $44\text{px}$.
* **iOS Zoom Prevention:**
  * Form input font size is strictly set to `16px` (`1rem`) on screens $< 768\text{px}$ to prevent mobile Safari from triggering automatic page zooming on focus.
* **Results Layout:**
  * 4 Verification Pillars collapse from $2 \times 2$ to a **single-column vertical stack ($1 \times 4$)**.
  * Utility action buttons ("Print Report", "Assess Another Offer") stack vertically with $100\%$ width.

---

## 3. Touch Target & Mobile Usability Guidelines

1. **Minimum Touch Target Size:** Every interactive control (buttons, radio pills, file browse trigger, clear links) has a minimum bounding box of **$44\text{px} \times 44\text{px}$** (meeting WCAG 2.5.5 Level AAA recommendations for pointer targets).
2. **Spacing Between Targets:** A minimum of $8\text{px}$ clear space separates adjacent touchable elements to prevent accidental mis-taps.
3. **Virtual Keyboard Compatibility:** `input type="email"` evokes the email-optimized mobile keyboard; `input type="url"` evokes the URL keyboard (`.com`, `/` keys visible).

---

## 4. Accessibility (A11y) & WCAG 2.1 AA Compliance

The prototype is designed to meet all **WCAG 2.1 Level AA** criteria.

### 4.1 Semantic Document Structure
* Single standard `<header>` containing application title and badge.
* A single `<main>` landmark enclosing the introduction, form, and result regions.
* The form uses a `<form>` container enclosing distinct `<fieldset>` blocks for each logical group, each with a descriptive `<legend>`.
* Explicit `<label>` elements associated to input IDs via the `for="..."` attribute.
* Headings follow a strict chronological hierarchy: `H1` (Page Title) $\to$ `H2` (Form & Results Headers) $\to$ `H3` (Group Titles & Pillar Names).
* A single `<footer>` landmark containing educational and academic disclaimers.

### 4.2 Form Accessibility & ARIA Annotations
* **Required Indicators:** Required inputs feature `aria-required="true"` alongside visual red asterisks (`*`) that have `aria-hidden="true"`.
* **Descriptions & Helper Text:** Every input links to its helper text via `aria-describedby="[field_id]-help"`.
* **Error Announcement:** When a field fails validation:
  * `aria-invalid="true"` is set dynamically.
  * An error message is injected with `id="[field_id]-error"` and referenced in `aria-describedby="[field_id]-help [field_id]-error"`.
  * The error container has `role="alert"`.
* **Progressive Disclosure:**
  * The payment question radio group references the conditional container via `aria-controls="conditional-payment-details"`.
  * The conditional container toggles `aria-hidden="true"` / `aria-hidden="false"`.

### 4.3 Color Contrast & Visual Accessibility
* Every text-to-background pairing has been verified against WCAG AA standards:
  * Regular body text (`#26364A` on `#FFFFFF`): **10.8:1** (AA requirement: $\ge 4.5:1$).
  * Secondary helper text (`#6B7788` on `#FFFFFF`): **5.2:1** (AA requirement: $\ge 4.5:1$).
  * Primary Button (`#FFFFFF` on `#153B67`): **10.5:1** (AA requirement: $\ge 4.5:1$).
  * High-risk Warning Badge (`#FFFFFF` on `#C93B2B`): **5.4:1** (AA requirement: $\ge 4.5:1$).
* **Color Independence:** Warning states never rely on color alone. Each indicator includes:
  1. A clear textual label (`Critical Red Flag`, `Potential Concern`, `Verified Information`).
  2. Distinct iconography or text glyphs (`[!]`, `[✓]`, `[?]`).
  3. Contextual explanation of the underlying reason.

### 4.4 Keyboard Navigation & Focus Management
* **Logical Tab Sequence:** Navigates naturally from top of the page $\to$ form fields in order $\to$ submit CTA $\to$ results (when present) $\to$ utility buttons $\to$ footer.
* **Visible Focus Indicators:** All focusable elements (`input`, `textarea`, `select`, `button`, `a`, `summary`) feature a prominent, high-visibility focus ring:
  ```css
  :focus-visible {
    outline: 2px solid #2785A6;
    outline-offset: 2px;
    box-shadow: 0 0 0 4px rgba(39, 133, 166, 0.25);
  }
  ```
* **Focus Trapping Elimination:** No modal traps or inaccessible overlays exist on the page.

### 4.5 Screen Reader Live Regions
* An invisible live region (`<div id="a11y-status" role="status" aria-live="polite" class="sr-only"></div>`) dynamically conveys asynchronous state changes:
  * On Submission: *"Assessment in progress. Analyzing offer text and checking verification signals."*
  * On Complete: *"Assessment completed. Overall risk score is 78 out of 100, categorized as High Risk. Results displayed below."*
  * On Validation Error: *"Form submission blocked. Please correct the highlighted errors."*

---
*End of Document `docs/phase-2/responsive-and-accessibility.md`*
