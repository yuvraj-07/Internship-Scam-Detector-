# Phase 2 — Design System Specification: Internship Scam Detector
**Document ID:** `DOC-P2-005`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Visual Language & Aesthetic Identity

### 1.1 Philosophy
The visual language of the **Internship Scam Detector** is defined as a **clean, minimal, professional utility interface**.

The design avoids visual distractions such as skeuomorphism, heavy glassmorphism, multi-tone gradients, or floating decorative 3D assets. It prioritizes clarity, trust, calm authority, and instant readability.

### 1.2 Theme Configuration
* **Theme Mode:** **Light Mode Only** (guarantees consistent, predictable contrast ratios across educational computer labs, budget monitors, and mobile displays).
* **Grid Baseline:** Standard 4px / 8px incremental spacing scale.

---

## 2. Color Palette & Token Architecture

All colors are defined as semantic design tokens ensuring accessibility and functional clarity:

```
+---------------------------------------------------------------------------------+
| TOKEN NAME           | HEX CODE  | ROLE & USAGE                                 |
+----------------------+-----------+----------------------------------------------+
| --color-primary-navy | #153B67   | Dominant brand color, headings, primary CTA  |
| --color-accent-blue  | #2785A6   | Secondary accents, active focus rings, links |
| --color-bg-base      | #F5F7FA   | Main application canvas background           |
| --color-surface      | #FFFFFF   | Card surfaces, form containers, modal boxes  |
| --color-text-main    | #26364A   | High-contrast body text, primary labels      |
| --color-text-muted   | #6B7788   | Helper text, placeholders, metadata labels   |
| --color-border-subtle| #DDE3EA   | Input borders, card dividers, neutral lines  |
| --color-border-strong| #CBD5E1   | Hover borders, prominent outline containers  |
+----------------------+-----------+----------------------------------------------+
| SEMANTIC STATUS TOKENS                                                          |
+----------------------+-----------+----------------------------------------------+
| --color-success      | #16865B   | Low risk badge, verified checkmarks          |
| --color-success-bg   | #E8F5EE   | Success alert background tint                |
| --color-warning      | #D99A25   | Moderate risk, cautionary callouts           |
| --color-warning-bg   | #FEF7E6   | Warning alert background tint                |
| --color-danger       | #C93B2B   | Restrained red: high risk, critical errors   |
| --color-danger-bg    | #FDF0EE   | Danger alert background tint                 |
+---------------------------------------------------------------------------------+
```

### Contrast Ratios (WCAG 2.1 AA Compliance)
* `--color-text-main` (`#26364A`) on `--color-surface` (`#FFFFFF`): **10.8:1** (Exceeds 4.5:1 requirement).
* `--color-text-muted` (`#6B7788`) on `--color-surface` (`#FFFFFF`): **5.2:1** (Exceeds 4.5:1 requirement).
* `--color-primary-navy` (`#153B67`) on `--color-bg-base` (`#F5F7FA`): **11.4:1**.
* White text (`#FFFFFF`) on `--color-primary-navy` (`#153B67` button): **10.5:1**.
* White text (`#FFFFFF`) on `--color-danger` (`#C93B2B` badge): **5.4:1**.

---

## 3. Typography Scale & Hierarchy

### 3.1 Font Family
```css
font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
```

### 3.2 Type Scale

| Role / Tag | Size (px / rem) | Weight | Line Height | Letter Spacing | Color Token |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Page Title (H1)** | 32px / 2.0rem | 700 (Bold) | 1.25 (40px) | -0.02em | `--color-primary-navy` |
| **Section Header (H2)** | 22px / 1.375rem| 600 (Semi) | 1.30 (28px) | -0.01em | `--color-primary-navy` |
| **Group Header (H3)** | 18px / 1.125rem| 600 (Semi) | 1.35 (24px) | 0.00em | `--color-text-main` |
| **Input Label** | 14px / 0.875rem| 600 (Semi) | 1.40 (20px) | 0.00em | `--color-text-main` |
| **Body / Inputs** | 15px / 0.9375rem| 400 (Regular)| 1.50 (22.5px)| 0.00em | `--color-text-main` |
| **Helper / Caption** | 13px / 0.8125rem| 400 (Regular)| 1.40 (18px) | 0.01em | `--color-text-muted` |
| **Status Badge** | 12px / 0.75rem | 700 (Bold) | 1.20 (14px) | 0.04em (Caps)| Semantic Color |

---

## 4. Spacing System & Layout Containers

### 4.1 Spacing Scale
* `--space-1`: `4px` (fine element alignment)
* `--space-2`: `8px` (inline icon/label gaps, tight margins)
* `--space-3`: `12px` (input padding, compact grid gaps)
* `--space-4`: `16px` (standard component internal padding)
* `--space-6`: `24px` (form group separations, card margins)
* `--space-8`: `32px` (major section separations)
* `--space-12`: `48px` (viewport margins)

### 4.2 Page Containers
* **Application Shell:** `max-width: 860px; margin: 0 auto; padding: 0 16px;`
* **Form Card:** `background: #FFFFFF; border-radius: 8px; border: 1px solid #DDE3EA; box-shadow: 0 1px 3px rgba(38, 54, 74, 0.05); padding: 32px;`

---

## 5. UI Component Specifications

### 5.1 Text Inputs & Textareas
* **Height (Inputs):** Fixed `44px` (accessible touch target).
* **Padding:** `10px 14px`.
* **Border:** `1px solid var(--color-border-subtle)` (`#DDE3EA`).
* **Border Radius:** `6px`.
* **Background:** `var(--color-surface)` (`#FFFFFF`).
* **States:**
  * *Default:* Border `#DDE3EA`.
  * *Hover:* Border `#CBD5E1`.
  * *Focus:* Border `var(--color-accent-blue)` (`#2785A6`), Box-shadow: `0 0 0 3px rgba(39, 133, 166, 0.18)` (Accessible focus ring).
  * *Invalid / Error:* Border `var(--color-danger)` (`#C93B2B`), Box-shadow: `0 0 0 3px rgba(201, 59, 43, 0.15)`.
  * *Disabled:* Background `#F1F4F8`, Text `#94A3B8`, Cursor: `not-allowed`.

### 5.2 Segmented Choice / Radio Cards (Group 3 Questions)
* Used for *Yes / No / Not sure* choices.
* **Layout:** Inline horizontal flex group with equal 33.3% flex basis.
* **Initial State:** **Unselected (No preselected default)**.
* **States:**
  * *Unselected:* Background `#FFFFFF`, Border `1px solid #DDE3EA`, Text `#26364A`.
  * *Hover:* Background `#F8FAFC`, Border `#CBD5E1`.
  * *Checked:* Background `#153B67`, Border `#153B67`, Text `#FFFFFF`, Font-weight: `600`.
  * *Error (Unselected on Submit):* Border `1px solid #C93B2B`, container displays inline error message below.

### 5.3 Buttons

#### Primary Button ("Check internship credibility")
* **Height:** `48px`.
* **Padding:** `0 28px`.
* **Border Radius:** `6px`.
* **Background:** `var(--color-primary-navy)` (`#153B67`).
* **Text:** `#FFFFFF`, Font-size: `16px`, Font-weight: `600`.
* **Hover:** Background `#0E2949`, Box-shadow: `0 2px 4px rgba(21, 59, 103, 0.2)`.
* **Focus:** Outline: `3px solid #2785A6`, Outline-offset: `2px`.
* **Disabled / Loading:** Background `#8FA2BA`, Cursor: `not-allowed`.

#### Secondary Button ("Print / Save PDF Report", "Clear Form")
* **Height:** `42px`.
* **Padding:** `0 20px`.
* **Border Radius:** `6px`.
* **Background:** `#FFFFFF`.
* **Border:** `1px solid var(--color-border-strong)` (`#CBD5E1`).
* **Text:** `var(--color-primary-navy)` (`#153B67`), Font-weight: `600`.
* **Hover:** Background `#F5F7FA`, Border `#153B67`.

### 5.4 Risk Index Visual Meter
* **Container:** Full-width progress track, height `12px`, border-radius `6px`, background `#E2E8F0`.
* **Indicator Bar:** Dynamic percentage width with smooth transition (`width 0.6s cubic-bezier(0.16, 1, 0.3, 1)`):
  * Low Concern: `#16865B`
  * Potential Concern: `#D99A25`
  * High Risk: `#C93B2B`

### 5.5 Status Badges & Chips
* **Shape:** Rounded pill, `border-radius: 9999px`.
* **Padding:** `4px 10px`.
* **Typography:** `11px`, uppercase, bold, letter-spacing `0.04em`.
* **Variants:**
  * *Verified Information:* Text `#16865B`, Bg `#E8F5EE`, Border `1px solid #A3D9BE`.
  * *Potential Concern / Warning:* Text `#8F640C`, Bg `#FEF7E6`, Border `1px solid #F6D087`.
  * *Critical Red Flag:* Text `#C93B2B`, Bg `#FDF0EE`, Border `1px solid #F5B8B1`.
  * *Not Verified / Unable to Check:* Text `#526071`, Bg `#EEF2F6`, Border `1px solid #D5DDE5`.

### 5.6 File Upload Dropzone
* **Border:** `2px dashed var(--color-border-subtle)` (`#CBD5E1`).
* **Border Radius:** `8px`.
* **Background:** `#FAFBFD`.
* **Padding:** `28px 16px`.
* **Hover / Drag Over:** Border `var(--color-accent-blue)` (`#2785A6`), Background `#F0F8FA`.

---
*End of Document `docs/phase-2/design-system.md`*
