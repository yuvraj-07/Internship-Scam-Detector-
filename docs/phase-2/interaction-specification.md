# Phase 2 — Interaction Specification: Internship Scam Detector
**Document ID:** `DOC-P2-006`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Interaction Lifecycle & State Architecture

The single-page prototype operates as a finite-state machine with four primary states:

```
[ STATE 1: IDLE / FORM FILLING ]
            │
            │ (User triggers "Check internship credibility")
            ▼
[ STATE 2: VALIDATING & SUBMITTING ]
       │                         │
       │ (Validation Fails)      │ (Validation Passes)
       ▼                         ▼
[ STATE 1 + ERRORS ]       [ STATE 3: ASSESSING (LOADING) ]
                                 │
                                 ├──────────────────────────────┐
                                 │ (Assessment Complete)        │ (Network/API Error)
                                 ▼                              ▼
                    [ STATE 4: RESULTS DISPLAYED ]    [ STATE 1 + SYSTEM ALERT ]
                                 │
                                 │ (User clicks "Assess Another Offer")
                                 ▼
                     [ STATE 1: RESET / EMPTY ]
```

---

## 2. Field-Level Micro-Interactions

### 2.1 Real-Time Text Input & Blur Handling
* **Typing Event:** As soon as a user begins typing into a field that previously displayed a validation error, the inline error styling is removed immediately to provide positive feedback.
* **Blur Event:** When a required field (`company_name`, `internship_role`, `offer_text`) loses focus without meeting validation criteria, an inline warning is rendered.
* **Character Counter:** The `offer_text` textarea displays a live character counter at the bottom right (`e.g., "142 / 10,000 characters"`). If fewer than 30 characters are entered, the counter displays in neutral muted gray; once 30 characters are reached, it highlights in subtle green.

### 2.2 Segmented Choice / Radio Group Interaction
* **Initial State:** `payment_requested`, `credentials_requested`, and `personal_documents_requested` (replacing retired `sensitive_info_requested`) render with **no preselected default choice**.
* **Keyboard Navigation:** Arrow keys (`Left` / `Right`) move focus between options (`Yes` and `No` for `payment_requested`; `Yes`, `No`, and `Not sure` for `credentials_requested` and `personal_documents_requested`). Pressing `Space` or `Enter` selects the highlighted option.
* **Visual Selection:** The selected option immediately transitions to high-contrast Navy background (`#153B67`) with white text via a $120\text{ms}$ smooth CSS ease.

---

## 3. Conditional Logic & Progressive Disclosure

### 3.1 Trigger Matrix

| Controlling Field | Selected Value | Target Container | Animation & Behavior |
| :--- | :--- | :--- | :--- |
| `payment_requested` | `yes` | `#conditional-payment-details` | Expands smoothly from `max-height: 0` to `max-height: 280px` ($200\text{ms}$ ease-out). Focus smoothly shifts to `payment_amount`. Reveals `payment_amount`, `payment_purpose`, and optional `payment_purpose_details`. |
| `payment_requested` | `no` | `#conditional-payment-details` | Collapses smoothly to `max-height: 0`. Clears and omits/`null`s values in `payment_amount`, `payment_purpose`, and `payment_purpose_details` so stale conditional fields are not sent. |

### 3.2 Accessibility for Conditional Content
* The trigger group has `aria-controls="conditional-payment-details"`.
* When collapsed: `#conditional-payment-details` has `aria-hidden="true"` and `display: none` so screen readers do not traverse hidden inputs.
* When expanded: `aria-hidden="false"` and inputs become focusable.

---

## 4. Form Submission & Loading State Workflow

### 4.1 Client-Side Validation Sequence
1. User clicks the primary button: **"Check internship credibility"**.
2. The browser intercepts standard form submission (`event.preventDefault()`).
3. An internal validation loop verifies:
   * `company_name`: Not empty, $\ge 2$ trimmed characters ($\le 150$).
   * `internship_role`: Not empty, $\ge 2$ trimmed characters ($\le 120$).
   * `offer_text`: Not empty, $\ge 30$ trimmed characters ($\le 10,000$).
   * `payment_requested`: An explicit choice (`yes` or `no`) must be selected (`not_sure` is not an option).
   * If `payment_requested == 'yes'`: `payment_amount` (1–50 chars) and `payment_purpose` (`registration`, `training`, `equipment`, `certificate`, `independent_course`, `other`) must be provided; optional `payment_purpose_details` ($\le 200$ trimmed chars, non-whitespace if provided) may accompany them.
   * `credentials_requested`: An explicit choice (`yes`, `no`, or `not_sure`) must be selected.
   * `personal_documents_requested`: An explicit choice (`yes`, `no`, or `not_sure`) must be selected.
   * If `recruiter_email` is filled: Must match valid email syntax ($\le 150$ chars).
   * If `company_website` is filled: Must match valid URL/domain syntax ($\le 255$ chars).
   * Optional `duration` ($\le 50$ chars), `stipend` ($\le 100$ chars), and `recruiter_name` ($\le 100$ chars) reject whitespace-only strings if supplied.

### 4.2 Handling Validation Failures
* If one or more fields fail validation:
  1. Halt submission.
  2. Add `is-invalid` CSS class to each failed input or radio group container.
  3. Display specific error messages in `<p class="field-error" role="alert">` elements below each field.
  4. Automatically set programmatic DOM focus (`element.focus()`) on the **first invalid field** in top-to-bottom page order.
  5. Announce through an `aria-live="assertive"` alert: *"Form contains validation errors. Please review the highlighted fields."*

### 4.3 Successful Submission & Loading State
* If all fields pass validation:
  1. The submit button is immediately disabled (`disabled="true"` and `aria-busy="true"`).
  2. The button text changes to:
     ```
     [ 🔄 Analyzing offer credibility and checking verification signals... ]
     ```
  3. A continuous, subtle SVG spinner animates beside the button text.
  4. All form fields are temporarily locked (`fieldset.disabled = true`) to prevent mid-flight tampering or accidental double submissions.
  5. The previous results container (if any) is smoothly faded out.

---

## 5. Result Rendering & Focus Management

### 5.1 Post-Assessment Transition
1. The backend API returns the assessment payload ($200\text{ OK}$).
2. The client unlocks the submit button and restores default text.
3. The `#assessment-result` container is populated with the rendered score, 4-pillar cards, warning indicators, and recommendations.
4. The `#assessment-result` container has its `hidden` attribute removed.
5. **Smooth Auto-Scroll:** The browser executes a smooth scroll down to the top of `#assessment-result`:
   ```javascript
   document.getElementById('assessment-result').scrollIntoView({
     behavior: 'smooth',
     block: 'start'
   });
   ```
6. **Focus Announcement:** Focus is transferred to the risk summary banner (`tabIndex="-1"`), announcing the overall assessment to screen readers via `aria-live="polite"`.

---

## 6. System Error Handling & Resilience

### 6.1 Network Timeout or Server Error ($500 / 503 / Timeout$)
* If the backend fails to respond within $15\text{ seconds}$ or returns an HTTP error:
  1. Disable the loading spinner.
  2. Unlock all form fields.
  3. Re-enable the submit button.
  4. Display a persistent, non-intrusive alert banner immediately above the submit button:
     ```
     ⚠️ Unable to complete assessment right now. The server could not be reached. 
     Your entered information has been preserved. Please try clicking "Check internship credibility" again.
     ```
  5. **Crucial Rule:** The user's typed inputs in all fields are **strictly preserved**; nothing is wiped or reset.

---

## 7. Form Reset & "Assess Another Offer" Flow

* When the user clicks **"Assess Another Offer"** in the results section or **"Clear Form"** below the form:
  1. Reset the HTML `<form>` to default values:
     * Clear all text fields.
     * Deselect all radio buttons in `payment_requested`, `credentials_requested`, and `personal_documents_requested` (no defaults).
     * Collapse conditional containers (`#conditional-payment-details`).
  2. Hide and clear the `#assessment-result` container.
  3. Clear all validation error states and uploaded file buffers.
  4. Smoothly scroll back to the top of the page.
  5. Place keyboard focus in the `company_name` input field.

---
*End of Document `docs/phase-2/interaction-specification.md`*
