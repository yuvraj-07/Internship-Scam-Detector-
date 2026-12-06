# Phase 2 — Wireframe Specification: Internship Scam Detector
**Document ID:** `DOC-P2-002`  
**Document Status:** Corrected Specification — Awaiting Final Phase 2 Approval  
**Version:** 1.1.0  
**Target Milestone:** Single-Page Academic Prototype  

---

## 1. Wireframe Overview & Layout Principles

This document defines the structural blueprint and visual hierarchy of the single-page prototype across two primary viewports:
1. **Desktop Viewport:** Standard desktop monitor or laptop screen ($\ge 1024\text{px}$). Features a centered, high-readability column (780px to 840px max width) with two-column inline pairs for compact input fields.
2. **Mobile Viewport:** Smartphone screen ($< 768\text{px}$). Stacks all form fields, segmented choice cards, and verification pillar cards vertically in a clean single-column sequence.

---

## 2. Desktop Wireframe Layout ($\ge 1024\text{px}$)

```
========================================================================================
[ HEADER ]
  [🛡️ Shield Icon]  INTERNSHIP SCAM DETECTOR             [ Academic Prototype • v1.1 ]
========================================================================================

----------------------------------------------------------------------------------------
[ INTRODUCTION SECTION ]
  Check an internship before you apply.
  Enter the company and offer details to identify potential warning signs and understand 
  what could be verified.
  🔒 Privacy Note: No personal passwords, banking credentials, or ID numbers are collected.
----------------------------------------------------------------------------------------

+--------------------------------------------------------------------------------------+
| [ FORM CONTAINER - Card Elevation 1 ]                                                |
|                                                                                      |
|  ### 1. COMPANY DETAILS                                                              |
|  +-------------------------------------+  +---------------------------------------+  |
|  | Company Name *                      |  | Company Website (Optional)            |  |
|  | [ Acme Technologies Pvt Ltd       ] |  | [ https://www.acmetech.com          ] |  |
|  | Helper: Enter name from the offer   |  | Helper: Include official domain       |  |
|  +-------------------------------------+  +---------------------------------------+  |
|  +-------------------------------------+  +---------------------------------------+  |
|  | Recruiter Name (Optional)           |  | Recruiter Email (Optional)            |  |
|  | [ John Doe                        ] |  | [ hr@acmetech.com                   ] |  |
|  | Helper: Individual who contacted you|  | Helper: Webmail is a weak indicator   |  |
|  +-------------------------------------+  +---------------------------------------+  |
|                                                                                      |
|  ----------------------------------------------------------------------------------  |
|                                                                                      |
|  ### 2. INTERNSHIP DETAILS                                                           |
|  +-------------------------------------+  +---------------------------------------+  |
|  | Internship Role / Title *           |  | Duration (Optional)                   |  |
|  | [ Software Engineering Intern     ] |  | [ 3 Months / Flexible               ] |  |
|  +-------------------------------------+  +---------------------------------------+  |
|  +--------------------------------------------------------------------------------+  |
|  | Stipend Details (Optional)                                                     |  |
|  | [ e.g. Rs 15,000 / month, Unpaid, or Performance-based                         ] |  |
|  +--------------------------------------------------------------------------------+  |
|  +--------------------------------------------------------------------------------+  |
|  | Internship Description or Offer Text *                                          |  |
|  | +----------------------------------------------------------------------------+ |  |
|  | | Dear Candidate, We are pleased to offer you the internship role. However,    | |  |
|  | | you must transfer Rs 2,500 for the security deposit and induction training...| |  |
|  | |                                                                            | |  |
|  | +----------------------------------------------------------------------------+ |  |
|  | Helper: Paste full offer letter text, email message, or WhatsApp conversation.    |  |
|  +--------------------------------------------------------------------------------+  |
|                                                                                      |
|  ----------------------------------------------------------------------------------  |
|                                                                                      |
|  ### 3. PAYMENT & SUSPICIOUS REQUESTS                                                |
|  Does the offer or recruiter ask you to pay money? * (No preselected default)        |
|  ( ) Yes                  ( ) No                  ( ) Not sure                       |
|                                                                                      |
|  [ CONDITIONAL SECTION: Visible only if 'Yes' is selected above ]                    |
|  +-------------------------------------+  +---------------------------------------+  |
|  | Payment Amount                      |  | Primary Purpose for Payment           |  |
|  | [ ₹ 2,500                         ] |  | [ Training / Registration Fee       ▼ ]|  |
|  +-------------------------------------+  +---------------------------------------+  |
|                                                                                      |
|  Does the recruiter ask for sensitive credentials or documents? * (No default)       |
|  (e.g., bank passwords, OTPs, Aadhaar OTP, original certificates, blank cheques)     |
|  ( ) Yes                  ( ) No                  ( ) Not sure                       |
|                                                                                      |
|  ----------------------------------------------------------------------------------  |
|                                                                                      |
|  ### 4. SUPPORTING EVIDENCE (OPTIONAL)                                               |
|  +--------------------------------------------------------------------------------+  |
|  |  📁 Drag & drop offer letter or screenshot here, or [ Browse Files ]           |  |
|  |  Supported files: PDF, PNG, JPG, WEBP • Max: 5 MB • Core tool works with text  |  |
|  +--------------------------------------------------------------------------------+  |
|                                                                                      |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ SUBMISSION & ACTIONS ]                                                             |
|                                                                                      |
|           [   🔍 CHECK INTERNSHIP CREDIBILITY   ]    [ Clear Form ]                  |
|                                                                                      |
|   (Loading State: [ 🔄 Analyzing offer credibility and checking verification... ])   |
+--------------------------------------------------------------------------------------+

========================================================================================
[ RESULTS SECTION - Renders dynamically below form post-assessment ]
========================================================================================

+--------------------------------------------------------------------------------------+
| [ OVERALL RISK SCORE BANNER ]                                                        |
|                                                                                      |
|  RISK ASSESSMENT: HIGH CONCERN DETECTED                                              |
|  Score: [ 78 / 100 ]   █████████████████████░░░░░░░  (Provisional Heuristic Index)   |
|                                                                                      |
|  Executive Summary:                                                                  |
|  This offer presents multiple high-risk indicators commonly associated with          |
|  recruitment fraud, including an upfront payment demand. Exercise caution.           |
|                                                                                      |
|  ⚠️ Impersonation Notice: Although a company named 'Acme Technologies' may exist,    |
|  this recruiter's domain does not authenticate this specific offer.                  |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ THE 4 DECOUPLED VERIFICATION PILLARS ]                                             |
|                                                                                      |
|  +--------------------------+  +--------------------------+                          |
|  | 🏢 Company Existence     |  | 🌐 Website Identity      |                          |
|  | Status: [ Verified ]     |  | Status: [ Not Verified ] |                          |
|  | Registered corporate     |  | No active website domain |                          |
|  | entity found in records. |  | provided for validation. |                          |
|  +--------------------------+  +--------------------------+                          |
|  +--------------------------+  +--------------------------+                          |
|  | 👤 Recruiter Identity    |  | 📄 Offer Credibility     |                          |
|  | Status: [ Warning ]      |  | Status: [ Critical ]     |                          |
|  | Sent via free public     |  | Upfront training fee and |                          |
|  | webmail (weak indicator).|  | urgency tactics detected.|                          |
|  +--------------------------+  +--------------------------+                          |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ IDENTIFIED WARNING INDICATORS & EVIDENCE ]                                         |
|                                                                                      |
|  [🔴 CRITICAL] Upfront Fee Demand                                                    |
|  Why it matters: Legitimate employers do not require interns to pay for training,    |
|  application processing, or security deposits.                                       |
|  Evidence snippet: "you must transfer Rs 2,500 for the security deposit..."          |
|  Status: Verified Input Finding                                                      |
|  ----------------------------------------------------------------------------------  |
|  [🟡 WEAK INDICATOR] Public Webmail Domain                                           |
|  Why it matters: Free webmail (@gmail.com) is common for personal use, but official  |
|  corporate hiring typically uses domain emails. (Not proof of fraud on its own).     |
|  Evidence snippet: "acme.hr.recruitment2026@gmail.com"                               |
|  Status: Verified Email Syntax                                                       |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ UNVERIFIED CHECKS & LIMITATIONS ]                                                  |
|  The following checks could not be completed:                                        |
|  • Physical office address could not be validated from the offer text.               |
|  • Note: Unverified checks do not indicate fraud; independent due diligence needed.  |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ RECOMMENDED NEXT STEPS FOR STUDENT ]                                               |
|  [ ] 1. Do NOT transfer any money or provide bank details under any circumstance.     |
|  [ ] 2. Visit the official corporate website directly and verify careers contact.    |
|  [ ] 3. Message the verified company LinkedIn page to check if this role exists.     |
|  [ ] 4. Consult your college placement cell or faculty mentor before responding.    |
+--------------------------------------------------------------------------------------+

+--------------------------------------------------------------------------------------+
| [ UTILITY ACTIONS ]                                                                  |
|           [ 🖨️ Print / Save PDF Report ]         [ 🔄 Assess Another Offer ]        |
+--------------------------------------------------------------------------------------+

========================================================================================
[ FOOTER ]
  Internship Scam Detector • Academic Prototype Project
  Disclaimer: Automated heuristic screening. Does not constitute legal advice.
========================================================================================
```

---

## 3. Mobile Wireframe Layout ($< 768\text{px}$)

```
============================================
[ HEADER ]
[🛡️] INTERNSHIP SCAM DETECTOR
Academic Prototype • v1.1
============================================

[ INTRO ]
Check an internship before you apply.
Enter company and offer details to spot red flags.
🔒 Privacy: No passwords or bank details stored.

+------------------------------------------+
| [ FORM CONTAINER ]                       |
|                                          |
| ### 1. COMPANY DETAILS                   |
| Company Name *                           |
| [ Acme Technologies Pvt Ltd            ] |
|                                          |
| Company Website (Optional)               |
| [ https://www.acmetech.com             ] |
|                                          |
| Recruiter Name (Optional)                |
| [ John Doe                             ] |
|                                          |
| Recruiter Email (Optional)               |
| [ hr@acmetech.com                      ] |
|                                          |
| ---------------------------------------- |
|                                          |
| ### 2. INTERNSHIP DETAILS                |
| Internship Role / Title *                |
| [ Software Engineering Intern          ] |
|                                          |
| Duration (Optional)                      |
| [ 3 Months                             ] |
|                                          |
| Stipend Details (Optional)               |
| [ Rs 15,000 / month                    ] |
|                                          |
| Offer Text / Job Description *           |
| +--------------------------------------+ |
| | Dear Candidate, We are pleased to    | |
| | offer you...                         | |
| +--------------------------------------+ |
|                                          |
| ---------------------------------------- |
|                                          |
| ### 3. PAYMENT & REQUESTS                |
| Ask you to pay money? * (No default)     |
| [ Yes ]  [ No ]  [ Not sure ]            |
|                                          |
| (If Yes selected:)                       |
|  Payment Amount                          |
|  [ ₹ 2,500                           ]  |
|  Payment Purpose                         |
|  [ Training Fee                      ▼ ] |
|                                          |
| Ask for credentials / bank info? *       |
| [ Yes ]  [ No ]  [ Not sure ]            |
|                                          |
| ---------------------------------------- |
|                                          |
| ### 4. SUPPORTING EVIDENCE (OPTIONAL)    |
| [ 📁 Browse / Upload Offer Document ]   |
| (PDF, PNG, JPG up to 5MB • Text priority)|
+------------------------------------------+

[ SUBMISSION ]
+------------------------------------------+
| [   🔍 CHECK CREDIBILITY (FULL WIDTH)  ] |
|               [ Clear Form ]             |
+------------------------------------------+

============================================
[ RESULTS CONTAINER (POST-SUBMIT) ]
============================================

+------------------------------------------+
| [ RISK OVERVIEW BANNER ]                 |
| RISK STATUS: HIGH CONCERN                |
| Score: 78 / 100                          |
| ████████████████░░░░                     |
|                                          |
| Summary: Upfront fee demand indicates    |
| severe risk. Exercise caution.           |
| ⚠️ Impersonation warning applies.        |
+------------------------------------------+

+------------------------------------------+
| [ 4 VERIFICATION PILLARS ]               |
|                                          |
| 🏢 Company Existence                     |
| [ Verified in Public Registry ]          |
|                                          |
| 🌐 Website Identity                      |
| [ Not Verified ]                         |
|                                          |
| 👤 Recruiter Identity                    |
| [ Warning: Free Webmail (Weak Flag) ]    |
|                                          |
| 📄 Offer Credibility                     |
| [ Critical: Fee Demand Detected ]        |
+------------------------------------------+

+------------------------------------------+
| [ WARNING INDICATORS ]                   |
| 🔴 Upfront Fee Demand                    |
| Never pay for an internship.             |
|                                          |
| 🟡 Free Email Domain                     |
| Weak indicator; not fraud on its own.    |
+------------------------------------------+

+------------------------------------------+
| [ LIMITATIONS & UNCHECKED ]              |
| • Address could not be validated.        |
+------------------------------------------+

+------------------------------------------+
| [ STUDENT ACTION STEPS ]                 |
| 1. Do not pay any money.                 |
| 2. Check official company website.       |
| 3. Consult college placement cell.       |
+------------------------------------------+

+------------------------------------------+
| [ ACTIONS ]                              |
| [ 🖨️ Print / Save Report ]              |
| [ 🔄 Check Another Offer ]               |
+------------------------------------------+

============================================
[ FOOTER ]
Academic Prototype • Educational tool only.
============================================
```

---

## 4. Visual & Structural Specifications Matrix

| Visual Block | Desktop Layout Behavior | Mobile Layout Behavior | Z-Index / Stacking |
| :--- | :--- | :--- | :--- |
| **Header** | Centered 840px container, flex space-between | Single-column flex, left-aligned | Base flow (`z-index: 1`) |
| **Intro** | Compact 2-line title + paragraph, centered text | Left-aligned, tight vertical spacing | Base flow |
| **Form Cards** | Two-column 50/50 CSS Grid for short inputs | Single-column 100% width stack | Base flow |
| **Conditional Fields** | Smooth height transition ($200\text{ms}$ ease-out) | Smooth height expansion, 100% width | Base flow |
| **CTA Buttons** | Centered flex group (Primary button + text link) | Full-width button with secondary below | Base flow |
| **Risk Banner** | Horizontal split: Score gauge left, narrative right | Vertical stack: Score gauge top, text below | Base flow |
| **4 Pillars** | 2x2 CSS Grid cards | 1x4 vertical stack cards | Base flow |
| **Warnings** | Full-width list with left-border color accents | Full-width cards with top badge | Base flow |
| **Utilities** | Centered side-by-side action buttons | Full-width stacked buttons | Base flow |

---
*End of Document `docs/phase-2/wireframe-specification.md`*
