/**
 * Frontend controller for the Internship Scam Detector single-page prototype.
 * Integrates strictly with POST /api/assess using text-safe DOM manipulation.
 */
(function (root) {
  "use strict";

  var API_ASSESS_ENDPOINT = "/api/assess";
  var REQUEST_TIMEOUT_MS = 15000;

  var MIN_COMPANY_NAME_LENGTH = 2;
  var MAX_COMPANY_NAME_LENGTH = 150;
  var MIN_ROLE_LENGTH = 2;
  var MAX_ROLE_LENGTH = 120;
  var MIN_OFFER_TEXT_LENGTH = 30;
  var MAX_OFFER_TEXT_LENGTH = 10000;
  var MAX_WEBSITE_LENGTH = 255;
  var MAX_HOSTNAME_LENGTH = 253;
  var MAX_EMAIL_LENGTH = 150;
  var MAX_EMAIL_LOCAL_LENGTH = 64;
  var MAX_RECRUITER_NAME_LENGTH = 100;
  var MAX_DURATION_LENGTH = 50;
  var MAX_STIPEND_LENGTH = 100;
  var MAX_PAYMENT_AMOUNT_LENGTH = 50;
  var MAX_PAYMENT_DETAILS_LENGTH = 200;

  var PAYMENT_REQUESTED_VALUES = new Set(["yes", "no"]);
  var TERNARY_CHOICE_VALUES = new Set(["yes", "no", "not_sure"]);
  var PAYMENT_PURPOSE_VALUES = new Set([
    "registration",
    "training",
    "equipment",
    "certificate",
    "independent_course",
    "other",
  ]);
  var VALID_RISK_CATEGORIES = new Set(["low", "potential", "high"]);

  var HOSTNAME_LABEL_RE = /^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$/;
  var EMAIL_LOCAL_RE = /^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$/;

  var FIELD_ORDER = [
    "company_name",
    "company_website",
    "recruiter_name",
    "recruiter_email",
    "internship_role",
    "duration",
    "stipend",
    "offer_text",
    "payment_requested",
    "payment_amount",
    "payment_purpose",
    "payment_purpose_details",
    "credentials_requested",
    "personal_documents_requested",
  ];

  var FINDING_STATUS_DESCRIPTIONS = {
    USER_REPORTED:
      "User Reported — Self-reported questionnaire selection (not an independently verified fact).",
    DETECTED_IN_TEXT:
      "Detected in Text — Automated pattern match inside submitted offer text (heuristic indicator).",
    INDEPENDENTLY_VERIFIED:
      "Independently Verified — Matched against local curated reference list (verifies list classification only, not employment or legitimacy).",
    DERIVED_FROM_SUBMITTED_INPUT:
      "Derived from Submitted Input — Structural comparison between entered inputs (requires independent verification).",
  };

  var UNVERIFIED_CHECK_LABELS = {
    company_website: "Company Website Check",
    recruiter_email: "Recruiter Email Check",
    company_reference_lookup: "Company Reference Dataset Lookup",
    public_webmail_classification: "Public Webmail Classification",
    website_authenticity: "Website Ownership & Authenticity",
    recruiter_employment_status: "Recruiter Employment & Authorization",
    credentials_requested: "Security Credentials Request Status",
    personal_documents_requested: "Personal Onboarding Documents Status",
  };

  function isPlainObject(value) {
    return typeof value === "object" && value !== null && !Array.isArray(value);
  }

  function isValidHostname(hostname) {
    if (typeof hostname !== "string" || !hostname || hostname.length > MAX_HOSTNAME_LENGTH) {
      return false;
    }
    if (hostname.startsWith(".") || hostname.endsWith(".") || hostname.includes("..")) {
      return false;
    }
    var labels = hostname.split(".");
    if (labels.length < 2) {
      return false;
    }
    for (var i = 0; i < labels.length; i += 1) {
      if (!HOSTNAME_LABEL_RE.test(labels[i])) {
        return false;
      }
    }
    var finalLabel = labels[labels.length - 1];
    return finalLabel.length >= 2 && /[A-Za-z]/.test(finalLabel);
  }

  function isValidWebsiteSyntax(rawUrl) {
    if (typeof rawUrl !== "string") {
      return false;
    }
    var trimmed = rawUrl.trim();
    if (!trimmed || trimmed.length > MAX_WEBSITE_LENGTH) {
      return false;
    }
    if (/\s/.test(trimmed) || trimmed.includes("@")) {
      return false;
    }

    var parseTarget;
    if (trimmed.includes("://")) {
      var schemeIdx = trimmed.indexOf("://");
      var scheme = trimmed.slice(0, schemeIdx).toLowerCase();
      var rest = trimmed.slice(schemeIdx + 3);
      if (scheme !== "http" && scheme !== "https") {
        return false;
      }
      if (!rest || rest.startsWith("/")) {
        return false;
      }
      parseTarget = trimmed;
    } else {
      var hostSegment = trimmed.split("/")[0];
      if (hostSegment.includes(":") && !hostSegment.split(":")[0].includes(".")) {
        return false;
      }
      parseTarget = "https://" + trimmed;
    }

    var authority = parseTarget.slice(parseTarget.indexOf("://") + 3).split(/[/?#]/)[0];
    if (!authority || authority.endsWith(":")) {
      return false;
    }
    var colonIdx = authority.lastIndexOf(":");
    if (colonIdx !== -1 && !authority.includes("]")) {
      var rawPort = authority.slice(colonIdx + 1);
      if (!/^\d+$/.test(rawPort)) {
        return false;
      }
      var portNum = Number(rawPort);
      if (!Number.isInteger(portNum) || portNum < 1 || portNum > 65535) {
        return false;
      }
    }

    try {
      var parsed = new URL(parseTarget);
      if (parsed.username || parsed.password) {
        return false;
      }
      return isValidHostname(parsed.hostname);
    } catch (_err) {
      return false;
    }
  }

  function isValidEmailSyntax(rawEmail) {
    if (typeof rawEmail !== "string") {
      return false;
    }
    var trimmed = rawEmail.trim();
    if (!trimmed || trimmed.length > MAX_EMAIL_LENGTH) {
      return false;
    }
    if (/\s/.test(trimmed)) {
      return false;
    }
    var parts = trimmed.split("@");
    if (parts.length !== 2) {
      return false;
    }
    var localPart = parts[0];
    var domainPart = parts[1];
    if (localPart.length < 1 || localPart.length > MAX_EMAIL_LOCAL_LENGTH) {
      return false;
    }
    if (localPart.startsWith(".") || localPart.endsWith(".") || localPart.includes("..")) {
      return false;
    }
    if (!EMAIL_LOCAL_RE.test(localPart)) {
      return false;
    }
    return isValidHostname(domainPart);
  }

  function normalizeText(value) {
    return typeof value === "string" ? value.trim() : "";
  }

  /**
   * Build exact POST /api/assess JSON payload conforming to backend schema.
   * Omits empty optional fields and strips conditional payment fields unless payment_requested === "yes".
   */
  function buildRequestPayload(values) {
    var payload = {
      company_name: normalizeText(values.company_name),
      internship_role: normalizeText(values.internship_role),
      offer_text: normalizeText(values.offer_text),
      payment_requested: values.payment_requested || "",
      credentials_requested: values.credentials_requested || "",
      personal_documents_requested: values.personal_documents_requested || "",
    };

    var optionalFields = [
      "company_website",
      "recruiter_name",
      "recruiter_email",
      "duration",
      "stipend",
    ];
    for (var i = 0; i < optionalFields.length; i += 1) {
      var field = optionalFields[i];
      var cleaned = normalizeText(values[field]);
      if (cleaned) {
        payload[field] = cleaned;
      }
    }

    if (values.payment_requested === "yes") {
      payload.payment_amount = normalizeText(values.payment_amount);
      payload.payment_purpose = normalizeText(values.payment_purpose);
      var details = normalizeText(values.payment_purpose_details);
      if (details) {
        payload.payment_purpose_details = details;
      }
    }

    return payload;
  }

  function validateSingleField(field, values) {
    var val = normalizeText(values[field]);
    switch (field) {
      case "company_name":
        if (!val) {
          return "Please enter the company name mentioned in the offer.";
        }
        if (val.length < MIN_COMPANY_NAME_LENGTH) {
          return "Company name must be at least 2 characters long.";
        }
        if (val.length > MAX_COMPANY_NAME_LENGTH) {
          return "Company name cannot exceed 150 characters.";
        }
        return null;

      case "company_website":
        if (!val) {
          return null;
        }
        if (val.length > MAX_WEBSITE_LENGTH) {
          return "Company website cannot exceed 255 characters.";
        }
        if (!isValidWebsiteSyntax(val)) {
          return "Please enter a valid website address (e.g., https://example.com or example.com).";
        }
        return null;

      case "recruiter_name":
        if (!val) {
          return null;
        }
        if (val.length > MAX_RECRUITER_NAME_LENGTH) {
          return "Recruiter name cannot exceed 100 characters.";
        }
        return null;

      case "recruiter_email":
        if (!val) {
          return null;
        }
        if (val.length > MAX_EMAIL_LENGTH) {
          return "Recruiter email cannot exceed 150 characters.";
        }
        if (!isValidEmailSyntax(val)) {
          return "Please enter a valid email address format (e.g., name@domain.com).";
        }
        return null;

      case "internship_role":
        if (!val) {
          return "Please enter the internship role or job title.";
        }
        if (val.length < MIN_ROLE_LENGTH) {
          return "Internship role must be at least 2 characters long.";
        }
        if (val.length > MAX_ROLE_LENGTH) {
          return "Internship role cannot exceed 120 characters.";
        }
        return null;

      case "duration":
        if (!val) {
          return null;
        }
        if (val.length > MAX_DURATION_LENGTH) {
          return "Duration cannot exceed 50 characters.";
        }
        return null;

      case "stipend":
        if (!val) {
          return null;
        }
        if (val.length > MAX_STIPEND_LENGTH) {
          return "Stipend cannot exceed 100 characters.";
        }
        return null;

      case "offer_text":
        if (!val) {
          return "Please paste the offer description or communication text.";
        }
        if (val.length < MIN_OFFER_TEXT_LENGTH) {
          return "Please provide at least 30 characters of the offer text so our system can analyze it effectively.";
        }
        if (val.length > MAX_OFFER_TEXT_LENGTH) {
          return "Offer text cannot exceed 10,000 characters.";
        }
        return null;

      case "payment_requested":
        if (!PAYMENT_REQUESTED_VALUES.has(values.payment_requested)) {
          return "Please select whether the recruiter is asking you to pay money (Yes or No).";
        }
        return null;

      case "payment_amount":
        if (values.payment_requested !== "yes") {
          return null;
        }
        if (!val) {
          return "Please specify the amount you were asked to pay.";
        }
        if (val.length > MAX_PAYMENT_AMOUNT_LENGTH) {
          return "Payment amount cannot exceed 50 characters.";
        }
        return null;

      case "payment_purpose":
        if (values.payment_requested !== "yes") {
          return null;
        }
        if (!PAYMENT_PURPOSE_VALUES.has(values.payment_purpose)) {
          return "Please select the stated reason or purpose for the payment.";
        }
        return null;

      case "payment_purpose_details":
        if (values.payment_requested !== "yes" || !val) {
          return null;
        }
        if (val.length > MAX_PAYMENT_DETAILS_LENGTH) {
          return "Payment purpose details cannot exceed 200 characters.";
        }
        return null;

      case "credentials_requested":
        if (!TERNARY_CHOICE_VALUES.has(values.credentials_requested)) {
          return "Please select whether the recruiter asks for sensitive account credentials (Yes, No, or Not sure).";
        }
        return null;

      case "personal_documents_requested":
        if (!TERNARY_CHOICE_VALUES.has(values.personal_documents_requested)) {
          return "Please select whether personal or identity documents are requested (Yes, No, or Not sure).";
        }
        return null;

      default:
        return null;
    }
  }

  function validateFormValues(values) {
    var fieldErrors = {};
    for (var i = 0; i < FIELD_ORDER.length; i += 1) {
      var field = FIELD_ORDER[i];
      var message = validateSingleField(field, values);
      if (message) {
        fieldErrors[field] = message;
      }
    }
    return {
      isValid: Object.keys(fieldErrors).length === 0,
      fieldErrors: fieldErrors,
    };
  }

  /**
   * Validate API 200 JSON payload before rendering to guard against malformed/unexpected responses.
   */
  function validateApiResultShape(data) {
    if (!isPlainObject(data)) {
      return false;
    }
    if (
      typeof data.risk_score !== "number" ||
      !Number.isFinite(data.risk_score) ||
      data.risk_score < 0 ||
      data.risk_score > 100
    ) {
      return false;
    }
    if (!VALID_RISK_CATEGORIES.has(data.risk_category)) {
      return false;
    }
    if (
      typeof data.risk_label !== "string" ||
      !data.risk_label.trim() ||
      typeof data.summary !== "string" ||
      typeof data.score_disclaimer !== "string"
    ) {
      return false;
    }
    if (!isPlainObject(data.verification_pillars)) {
      return false;
    }
    var requiredPillars = [
      "company_existence",
      "website_identity",
      "recruiter_identity",
      "offer_credibility",
    ];
    for (var i = 0; i < requiredPillars.length; i += 1) {
      if (!isPlainObject(data.verification_pillars[requiredPillars[i]])) {
        return false;
      }
    }
    if (
      !Array.isArray(data.warning_indicators) ||
      !Array.isArray(data.unverified_checks) ||
      !Array.isArray(data.suppressed_indicators) ||
      !Array.isArray(data.recommendations)
    ) {
      return false;
    }
    return true;
  }

  function createElementWithText(doc, tagName, className, text) {
    var el = doc.createElement(tagName);
    if (className) {
      el.className = className;
    }
    if (text !== undefined && text !== null) {
      el.textContent = String(text);
    }
    return el;
  }

  function appendMetaRow(doc, dl, label, value) {
    if (value === undefined || value === null || value === "") {
      return;
    }
    dl.appendChild(createElementWithText(doc, "dt", "", label));
    dl.appendChild(createElementWithText(doc, "dd", "", value));
  }

  function getCategoryBadgeVisuals(riskCategory, riskLabel) {
    if (riskCategory === "high") {
      return { className: "status-pill pill-high", text: "[!] " + riskLabel };
    }
    if (riskCategory === "potential") {
      return { className: "status-pill pill-potential", text: "[!] " + riskLabel };
    }
    return { className: "status-pill pill-low", text: "[OK] " + riskLabel };
  }

  function getCompanyPillarBadge(status) {
    if (status === "LISTED_IN_REFERENCE_DATASET") {
      return { className: "status-pill pill-info", text: "[i] Listed in Reference Dataset" };
    }
    if (status === "NOT_FOUND_IN_REFERENCE_DATASET") {
      return { className: "status-pill pill-neutral", text: "[?] Not Found in Reference Dataset" };
    }
    return { className: "status-pill pill-neutral", text: "[?] Unable to Determine" };
  }

  function getWebsitePillarBadge(pillar) {
    var auth = pillar.website_authenticity || "NOT_VERIFIED";
    if (pillar.domain_syntax === "INVALID") {
      return { className: "status-pill pill-warning", text: "[!] Invalid Syntax / Authenticity Not Verified" };
    }
    if (pillar.domain_syntax === "NOT_PROVIDED") {
      return { className: "status-pill pill-neutral", text: "[?] Website Not Provided" };
    }
    return { className: "status-pill pill-neutral", text: "[?] Authenticity: " + auth };
  }

  function getRecruiterPillarBadge(pillar) {
    if (pillar.provider_classification === "LISTED_PUBLIC_WEBMAIL") {
      return { className: "status-pill pill-warning", text: "[!] Public Webmail Provider" };
    }
    if (pillar.domain_relationship === "POTENTIAL_MISMATCH") {
      return { className: "status-pill pill-warning", text: "[!] Domain Mismatch Observed" };
    }
    if (pillar.domain_relationship === "STRUCTURALLY_RELATED") {
      return { className: "status-pill pill-info", text: "[i] Corporate Domain Alignment Observed" };
    }
    if (pillar.email_syntax === "INVALID") {
      return { className: "status-pill pill-warning", text: "[!] Invalid Email Syntax" };
    }
    return { className: "status-pill pill-neutral", text: "[?] Unable to Assess" };
  }

  function getOfferPillarBadge(status) {
    if (status === "Critical Red Flag") {
      return { className: "status-pill pill-critical", text: "[!] Critical Red Flag" };
    }
    if (status === "Potential Concern") {
      return { className: "status-pill pill-warning", text: "[!] Potential Concern" };
    }
    return { className: "status-pill pill-verified", text: "[OK] " + (status || "No Red Flags Detected") };
  }

  function buildPillarCards(doc, pillars) {
    var cards = [];

    // 1. Company Existence
    var company = pillars.company_existence;
    var companyCard = createElementWithText(doc, "article", "pillar-card", null);
    var companyHeader = createElementWithText(doc, "div", "pillar-header", null);
    companyHeader.appendChild(createElementWithText(doc, "h4", "pillar-title", "Company Existence"));
    var companyBadge = getCompanyPillarBadge(company.status);
    companyHeader.appendChild(createElementWithText(doc, "span", companyBadge.className, companyBadge.text));
    companyCard.appendChild(companyHeader);

    var companyDl = createElementWithText(doc, "dl", "pillar-meta-list", null);
    appendMetaRow(doc, companyDl, "Raw Status", company.status || "UNABLE_TO_DETERMINE");
    appendMetaRow(doc, companyDl, "Reference ID", company.matched_company_id);
    appendMetaRow(doc, companyDl, "Matched Entry", company.matched_name || "None");
    appendMetaRow(doc, companyDl, "Match Type", company.match_type || "None");
    appendMetaRow(doc, companyDl, "Reference Source", company.source || "Local reference dataset");
    if (Array.isArray(company.official_domains) && company.official_domains.length > 0) {
      var domainNames = [];
      for (var d = 0; d < company.official_domains.length; d += 1) {
        if (company.official_domains[d] && company.official_domains[d].domain) {
          domainNames.push(company.official_domains[d].domain);
        }
      }
      if (domainNames.length > 0) {
        appendMetaRow(doc, companyDl, "Recorded Domains", domainNames.join(", "));
      }
    }
    companyCard.appendChild(companyDl);
    companyCard.appendChild(createElementWithText(doc, "p", "pillar-details", company.details || ""));
    if (Array.isArray(company.sources) && company.sources.length > 0) {
      var sourceTitles = [];
      for (var s = 0; s < company.sources.length; s += 1) {
        var src = company.sources[s];
        if (src && src.title) {
          sourceTitles.push(src.title + (src.publisher ? " (" + src.publisher + ")" : ""));
        }
      }
      if (sourceTitles.length > 0) {
        companyCard.appendChild(
          createElementWithText(doc, "p", "pillar-sources", "Cited source(s): " + sourceTitles.join("; "))
        );
      }
    }
    cards.push(companyCard);

    // 2. Website Identity
    var website = pillars.website_identity;
    var websiteCard = createElementWithText(doc, "article", "pillar-card", null);
    var websiteHeader = createElementWithText(doc, "div", "pillar-header", null);
    websiteHeader.appendChild(createElementWithText(doc, "h4", "pillar-title", "Website Identity"));
    var websiteBadge = getWebsitePillarBadge(website);
    websiteHeader.appendChild(createElementWithText(doc, "span", websiteBadge.className, websiteBadge.text));
    websiteCard.appendChild(websiteHeader);

    var websiteDl = createElementWithText(doc, "dl", "pillar-meta-list", null);
    appendMetaRow(doc, websiteDl, "Domain Syntax", website.domain_syntax || "NOT_PROVIDED");
    appendMetaRow(doc, websiteDl, "Extracted Hostname", website.hostname || "None");
    appendMetaRow(doc, websiteDl, "Domain Relationship", website.domain_relationship || "NOT_COMPARABLE");
    appendMetaRow(doc, websiteDl, "Website Authenticity", website.website_authenticity || "NOT_VERIFIED");
    websiteCard.appendChild(websiteDl);
    websiteCard.appendChild(createElementWithText(doc, "p", "pillar-details", website.details || ""));
    cards.push(websiteCard);

    // 3. Recruiter Identity
    var recruiter = pillars.recruiter_identity;
    var recruiterCard = createElementWithText(doc, "article", "pillar-card", null);
    var recruiterHeader = createElementWithText(doc, "div", "pillar-header", null);
    recruiterHeader.appendChild(createElementWithText(doc, "h4", "pillar-title", "Recruiter Identity"));
    var recruiterBadge = getRecruiterPillarBadge(recruiter);
    recruiterHeader.appendChild(createElementWithText(doc, "span", recruiterBadge.className, recruiterBadge.text));
    recruiterCard.appendChild(recruiterHeader);

    var recruiterDl = createElementWithText(doc, "dl", "pillar-meta-list", null);
    appendMetaRow(doc, recruiterDl, "Email Syntax", recruiter.email_syntax || "NOT_PROVIDED");
    appendMetaRow(doc, recruiterDl, "Email Domain", recruiter.email_domain || "None");
    appendMetaRow(doc, recruiterDl, "Provider Classification", recruiter.provider_classification || "NOT_PROVIDED");
    appendMetaRow(doc, recruiterDl, "Domain Comparison", recruiter.domain_comparison || "Unable to assess");
    appendMetaRow(doc, recruiterDl, "Domain Relationship", recruiter.domain_relationship || "NOT_COMPARABLE");
    recruiterCard.appendChild(recruiterDl);
    recruiterCard.appendChild(createElementWithText(doc, "p", "pillar-details", recruiter.details || ""));
    cards.push(recruiterCard);

    // 4. Offer Credibility
    var offer = pillars.offer_credibility;
    var offerCard = createElementWithText(doc, "article", "pillar-card", null);
    var offerHeader = createElementWithText(doc, "div", "pillar-header", null);
    offerHeader.appendChild(createElementWithText(doc, "h4", "pillar-title", "Offer Credibility"));
    var offerBadge = getOfferPillarBadge(offer.status);
    offerHeader.appendChild(createElementWithText(doc, "span", offerBadge.className, offerBadge.text));
    offerCard.appendChild(offerHeader);
    offerCard.appendChild(createElementWithText(doc, "p", "pillar-details", offer.details || ""));
    cards.push(offerCard);

    return cards;
  }

  function getSeverityDisplay(severity) {
    if (severity === "Critical") {
      return {
        itemClass: "warning-item warning-item--critical",
        badgeClass: "status-pill pill-critical",
        label: "[!] Critical",
      };
    }
    if (severity === "Moderate") {
      return {
        itemClass: "warning-item warning-item--moderate",
        badgeClass: "status-pill pill-warning",
        label: "[!] Moderate",
      };
    }
    return {
      itemClass: "warning-item warning-item--weak",
      badgeClass: "status-pill pill-info",
      label: "[i] Weak Indicator",
    };
  }

  function renderWarningIndicators(doc, container, warnings) {
    container.textContent = "";
    if (!warnings.length) {
      container.appendChild(
        createElementWithText(
          doc,
          "p",
          "warning-empty",
          "No defined warning indicators were triggered from the submitted offer details. Note: Absence of detected red flags does not guarantee offer authenticity."
        )
      );
      return;
    }

    for (var i = 0; i < warnings.length; i += 1) {
      var ind = warnings[i];
      if (!isPlainObject(ind)) {
        continue;
      }
      var sev = getSeverityDisplay(ind.severity);
      var item = createElementWithText(doc, "article", sev.itemClass, null);

      var top = createElementWithText(doc, "div", "warning-top", null);
      var titleText = (ind.name || ind.code || "Warning Indicator") + (ind.code ? " (" + ind.code + ")" : "");
      top.appendChild(createElementWithText(doc, "h4", "warning-title", titleText));

      var badges = createElementWithText(doc, "div", "warning-badges", null);
      badges.appendChild(createElementWithText(doc, "span", sev.badgeClass, sev.label));
      var pts = typeof ind.score_contribution === "number" ? "+" + ind.score_contribution + " pts" : "";
      if (pts) {
        badges.appendChild(createElementWithText(doc, "span", "warning-points", pts));
      }
      top.appendChild(badges);
      item.appendChild(top);

      var statusCode = ind.finding_status || "UNABLE_TO_ASSESS";
      var statusDesc =
        FINDING_STATUS_DESCRIPTIONS[statusCode] ||
        "Heuristic attribution status (" + statusCode + ").";
      var statusRow = createElementWithText(doc, "p", "finding-status-row", null);
      statusRow.appendChild(createElementWithText(doc, "span", "finding-status-code", statusCode));
      statusRow.appendChild(doc.createTextNode(statusDesc));
      item.appendChild(statusRow);

      if (ind.supporting_evidence) {
        var evidenceBox = createElementWithText(doc, "div", "warning-evidence", null);
        evidenceBox.appendChild(
          createElementWithText(doc, "span", "warning-evidence-label", "Supporting Evidence:")
        );
        evidenceBox.appendChild(doc.createTextNode(" " + ind.supporting_evidence));
        item.appendChild(evidenceBox);
      }

      if (ind.explanation) {
        item.appendChild(createElementWithText(doc, "p", "warning-explanation", ind.explanation));
      }

      item.appendChild(
        createElementWithText(
          doc,
          "p",
          "warning-meta",
          "Check availability: " + (ind.check_availability || "AVAILABLE")
        )
      );

      container.appendChild(item);
    }
  }

  function renderSuppressedIndicators(doc, detailsEl, countEl, listEl, suppressed) {
    listEl.textContent = "";
    if (!suppressed || suppressed.length === 0) {
      detailsEl.hidden = true;
      countEl.textContent = "0";
      return;
    }

    detailsEl.hidden = false;
    countEl.textContent = String(suppressed.length);
    for (var i = 0; i < suppressed.length; i += 1) {
      var item = suppressed[i];
      if (!isPlainObject(item)) {
        continue;
      }
      var text = (item.code || "Indicator") + ": " + (item.reason || "Consolidated to avoid duplicate scoring.");
      if (item.retained_evidence) {
        text += ' (Retained excerpt: "' + item.retained_evidence + '")';
      }
      listEl.appendChild(createElementWithText(doc, "li", "", text));
    }
  }

  function renderUnverifiedChecks(doc, listEl, unverified) {
    listEl.textContent = "";
    if (!unverified || unverified.length === 0) {
      var fallbackLi = createElementWithText(doc, "li", "unverified-item", null);
      fallbackLi.appendChild(
        createElementWithText(
          doc,
          "p",
          "unverified-reason",
          "No additional unverified checks were reported, though automated offline screening cannot verify external corporate ownership or live employment records."
        )
      );
      listEl.appendChild(fallbackLi);
      return;
    }

    for (var i = 0; i < unverified.length; i += 1) {
      var entry = unverified[i];
      if (!isPlainObject(entry)) {
        continue;
      }
      var li = createElementWithText(doc, "li", "unverified-item", null);
      var top = createElementWithText(doc, "div", "unverified-item-top", null);
      var checkKey = entry.check || "unverified_check";
      var label = UNVERIFIED_CHECK_LABELS[checkKey] || checkKey.replace(/_/g, " ");
      top.appendChild(createElementWithText(doc, "span", "unverified-check-name", label + " (" + checkKey + ")"));
      top.appendChild(
        createElementWithText(doc, "span", "status-pill pill-neutral", "[?] " + (entry.status || "UNAVAILABLE"))
      );
      li.appendChild(top);
      li.appendChild(createElementWithText(doc, "p", "unverified-reason", entry.reason || ""));
      listEl.appendChild(li);
    }
  }

  function renderRecommendations(doc, listEl, recommendations) {
    listEl.textContent = "";
    for (var i = 0; i < recommendations.length; i += 1) {
      if (typeof recommendations[i] === "string" && recommendations[i].trim()) {
        listEl.appendChild(createElementWithText(doc, "li", "", recommendations[i]));
      }
    }
  }

  function formatErrorFromResponse(status, errorBody) {
    var errObj = isPlainObject(errorBody) && isPlainObject(errorBody.error) ? errorBody.error : null;
    var code = errObj && typeof errObj.code === "string" ? errObj.code : "";
    var msg = errObj && typeof errObj.message === "string" ? errObj.message : "";
    var fieldErrors = errObj && isPlainObject(errObj.field_errors) ? errObj.field_errors : null;

    if (status === 400 && code === "validation_error") {
      return {
        title: "Validation Error",
        message: msg || "The submitted assessment data contains invalid or missing fields.",
        fieldErrors: fieldErrors || {},
      };
    }
    if (status === 400) {
      return {
        title: "Invalid Request Format",
        message: msg || "The request could not be processed as valid JSON. Please review your entries and try again.",
        fieldErrors: null,
      };
    }
    if (status === 413 || code === "request_entity_too_large") {
      return {
        title: "Request Too Large (413)",
        message:
          (msg || "The request payload exceeds the 1 MB maximum limit.") +
          " Please shorten your text entries. Your form data has been preserved.",
        fieldErrors: null,
      };
    }
    if (status === 415 || code === "unsupported_media_type") {
      return {
        title: "Unsupported Content Type (415)",
        message: msg || "The assessment endpoint only accepts application/json requests.",
        fieldErrors: null,
      };
    }
    if (status === 404 || status === 405) {
      return {
        title: "Service Route Unavailable (" + status + ")",
        message: msg || "The assessment API route rejected this request method or path.",
        fieldErrors: null,
      };
    }
    return {
      title: "Unable to Complete Assessment",
      message:
        "The assessment service could not complete your request right now. Your entered information has been preserved. Please try again.",
      fieldErrors: null,
    };
  }

  function initApp(doc, fetchFn) {
    var activeDoc = doc || (typeof document !== "undefined" ? document : null);
    if (!activeDoc) {
      return null;
    }
    var activeFetch = fetchFn || (typeof fetch === "function" ? fetch.bind(root) : null);

    var form = activeDoc.getElementById("assessment-form");
    if (!form) {
      return null;
    }

    var fieldsWrapper = activeDoc.getElementById("form-fields-wrapper");
    var submitBtn = activeDoc.getElementById("submit-btn");
    var submitSpinner = activeDoc.getElementById("submit-spinner");
    var submitBtnText = activeDoc.getElementById("submit-btn-text");
    var clearFormBtn = activeDoc.getElementById("clear-form-btn");
    var apiErrorBanner = activeDoc.getElementById("api-error-banner");
    var a11yStatus = activeDoc.getElementById("a11y-status");

    var conditionalPanel = activeDoc.getElementById("conditional-payment-details");
    var offerTextEl = activeDoc.getElementById("offer_text");
    var offerCounterEl = activeDoc.getElementById("offer_text-counter");

    var resultSection = activeDoc.getElementById("assessment-result");
    var riskSummaryCard = activeDoc.getElementById("risk-summary-card");
    var resultCategoryBadge = activeDoc.getElementById("result-category-badge");
    var resultMeta = activeDoc.getElementById("result-meta");
    var resultRiskScore = activeDoc.getElementById("result-risk-score");
    var riskMeterTrack = activeDoc.getElementById("risk-meter-track");
    var riskMeterFill = activeDoc.getElementById("risk-meter-fill");
    var resultSummary = activeDoc.getElementById("result-summary");
    var impersonationBox = activeDoc.getElementById("result-impersonation-notice");
    var impersonationText = activeDoc.getElementById("impersonation-notice-text");
    var scoreDisclaimer = activeDoc.getElementById("result-score-disclaimer");
    var pillarsGrid = activeDoc.getElementById("pillars-grid");
    var warningsContainer = activeDoc.getElementById("warnings-container");
    var suppressedDetails = activeDoc.getElementById("suppressed-details");
    var suppressedCount = activeDoc.getElementById("suppressed-count");
    var suppressedList = activeDoc.getElementById("suppressed-list");
    var unverifiedList = activeDoc.getElementById("unverified-list");
    var recommendationsList = activeDoc.getElementById("recommendations-list");
    var printReportBtn = activeDoc.getElementById("print-report-btn");
    var resetAfterResultBtn = activeDoc.getElementById("reset-after-result-btn");

    var state = {
      isSubmitting: false,
    };

    var textFieldIds = [
      "company_name",
      "company_website",
      "recruiter_name",
      "recruiter_email",
      "internship_role",
      "duration",
      "stipend",
      "offer_text",
      "payment_amount",
      "payment_purpose",
      "payment_purpose_details",
    ];
    var radioGroupNames = [
      "payment_requested",
      "credentials_requested",
      "personal_documents_requested",
    ];
    var requiredBlurFields = ["company_name", "internship_role", "offer_text"];

    function getCheckedRadioValue(name) {
      var radios = form.querySelectorAll('input[type="radio"][name="' + name + '"]');
      for (var i = 0; i < radios.length; i += 1) {
        if (radios[i].checked) {
          return radios[i].value;
        }
      }
      return "";
    }

    function readFormValues() {
      var values = {};
      for (var i = 0; i < textFieldIds.length; i += 1) {
        var el = activeDoc.getElementById(textFieldIds[i]);
        values[textFieldIds[i]] = el ? el.value : "";
      }
      for (var j = 0; j < radioGroupNames.length; j += 1) {
        values[radioGroupNames[j]] = getCheckedRadioValue(radioGroupNames[j]);
      }
      return values;
    }

    function syncSegmentedClasses() {
      var options = form.querySelectorAll(".segmented-option");
      for (var i = 0; i < options.length; i += 1) {
        var input = options[i].querySelector('input[type="radio"]');
        if (input && input.checked) {
          options[i].classList.add("is-checked");
        } else {
          options[i].classList.remove("is-checked");
        }
      }
    }

    function announceStatus(message) {
      if (a11yStatus) {
        a11yStatus.textContent = message;
      }
    }

    function updateOfferCounter() {
      if (!offerTextEl || !offerCounterEl) {
        return;
      }
      var len = offerTextEl.value.length;
      var trimmedLen = offerTextEl.value.trim().length;
      offerCounterEl.textContent = len.toLocaleString() + " / 10,000 characters";
      if (trimmedLen >= MIN_OFFER_TEXT_LENGTH) {
        offerCounterEl.classList.add("is-ready");
      } else {
        offerCounterEl.classList.remove("is-ready");
      }
    }

    function showApiError(title, message) {
      if (!apiErrorBanner) {
        return;
      }
      apiErrorBanner.textContent = "";
      apiErrorBanner.appendChild(createElementWithText(activeDoc, "p", "system-alert-title", title));
      apiErrorBanner.appendChild(createElementWithText(activeDoc, "p", "system-alert-message", message));
      apiErrorBanner.hidden = false;
    }

    function clearApiError() {
      if (!apiErrorBanner) {
        return;
      }
      apiErrorBanner.hidden = true;
      apiErrorBanner.textContent = "";
    }

    function getBaseDescribedBy(field) {
      if (field === "offer_text") {
        return "offer_text-help offer_text-counter";
      }
      return field + "-help";
    }

    function clearFieldError(field) {
      var errEl = activeDoc.getElementById(field + "-error");
      if (errEl && errEl.parentNode) {
        errEl.parentNode.removeChild(errEl);
      }

      if (radioGroupNames.indexOf(field) !== -1) {
        var groupEl = activeDoc.getElementById(field + "-group");
        if (groupEl) {
          var seg = groupEl.querySelector(".segmented-group");
          if (seg) {
            seg.classList.remove("is-invalid");
          }
          groupEl.removeAttribute("aria-invalid");
          groupEl.setAttribute("aria-describedby", getBaseDescribedBy(field));
        }
        return;
      }

      var inputEl = activeDoc.getElementById(field);
      if (inputEl) {
        inputEl.classList.remove("is-invalid");
        inputEl.removeAttribute("aria-invalid");
        inputEl.setAttribute("aria-describedby", getBaseDescribedBy(field));
      }
    }

    function setFieldError(field, message) {
      clearFieldError(field);
      var errorId = field + "-error";
      var errP = createElementWithText(activeDoc, "p", "field-error", message);
      errP.id = errorId;
      errP.setAttribute("role", "alert");

      if (radioGroupNames.indexOf(field) !== -1) {
        var groupEl = activeDoc.getElementById(field + "-group");
        if (groupEl) {
          var seg = groupEl.querySelector(".segmented-group");
          if (seg) {
            seg.classList.add("is-invalid");
          }
          groupEl.setAttribute("aria-invalid", "true");
          groupEl.setAttribute("aria-describedby", getBaseDescribedBy(field) + " " + errorId);
          groupEl.appendChild(errP);
        }
        return;
      }

      var blockEl = activeDoc.getElementById("field-" + field);
      var inputEl = activeDoc.getElementById(field);
      if (inputEl) {
        inputEl.classList.add("is-invalid");
        inputEl.setAttribute("aria-invalid", "true");
        inputEl.setAttribute("aria-describedby", getBaseDescribedBy(field) + " " + errorId);
      }
      if (blockEl) {
        blockEl.appendChild(errP);
      }
    }

    function clearAllFieldErrors() {
      for (var i = 0; i < FIELD_ORDER.length; i += 1) {
        clearFieldError(FIELD_ORDER[i]);
      }
    }

    function applyFieldErrors(fieldErrors) {
      for (var i = 0; i < FIELD_ORDER.length; i += 1) {
        var field = FIELD_ORDER[i];
        if (fieldErrors[field]) {
          setFieldError(field, fieldErrors[field]);
        }
      }
      var unknownKeys = Object.keys(fieldErrors).filter(function (k) {
        return FIELD_ORDER.indexOf(k) === -1;
      });
      if (unknownKeys.length > 0) {
        var firstMsg = fieldErrors[unknownKeys[0]];
        showApiError("Validation Error", String(firstMsg));
      }
    }

    function focusFirstInvalidField(fieldErrors) {
      for (var i = 0; i < FIELD_ORDER.length; i += 1) {
        var field = FIELD_ORDER[i];
        if (!fieldErrors[field]) {
          continue;
        }
        if (radioGroupNames.indexOf(field) !== -1) {
          var firstRadio = form.querySelector('input[type="radio"][name="' + field + '"]');
          if (firstRadio && typeof firstRadio.focus === "function") {
            firstRadio.focus();
            return;
          }
        } else {
          var inputEl = activeDoc.getElementById(field);
          if (inputEl && typeof inputEl.focus === "function") {
            inputEl.focus();
            return;
          }
        }
      }
    }

    function collapseAndClearConditionalPayment() {
      var amountEl = activeDoc.getElementById("payment_amount");
      var purposeEl = activeDoc.getElementById("payment_purpose");
      var detailsEl = activeDoc.getElementById("payment_purpose_details");

      if (amountEl) {
        amountEl.value = "";
        amountEl.removeAttribute("required");
        amountEl.removeAttribute("aria-required");
      }
      if (purposeEl) {
        purposeEl.value = "";
        purposeEl.removeAttribute("required");
        purposeEl.removeAttribute("aria-required");
      }
      if (detailsEl) {
        detailsEl.value = "";
      }

      clearFieldError("payment_amount");
      clearFieldError("payment_purpose");
      clearFieldError("payment_purpose_details");

      if (conditionalPanel) {
        conditionalPanel.hidden = true;
        conditionalPanel.setAttribute("aria-hidden", "true");
      }
    }

    function expandConditionalPayment(moveFocus) {
      var amountEl = activeDoc.getElementById("payment_amount");
      var purposeEl = activeDoc.getElementById("payment_purpose");
      if (amountEl) {
        amountEl.setAttribute("required", "");
        amountEl.setAttribute("aria-required", "true");
      }
      if (purposeEl) {
        purposeEl.setAttribute("required", "");
        purposeEl.setAttribute("aria-required", "true");
      }
      if (conditionalPanel) {
        conditionalPanel.hidden = false;
        conditionalPanel.setAttribute("aria-hidden", "false");
      }
      if (moveFocus && amountEl && typeof amountEl.focus === "function") {
        amountEl.focus();
      }
    }

    function hideAndClearResults() {
      if (!resultSection) {
        return;
      }
      resultSection.hidden = true;
      if (pillarsGrid) {
        pillarsGrid.textContent = "";
      }
      if (warningsContainer) {
        warningsContainer.textContent = "";
      }
      if (suppressedList) {
        suppressedList.textContent = "";
      }
      if (suppressedDetails) {
        suppressedDetails.hidden = true;
      }
      if (unverifiedList) {
        unverifiedList.textContent = "";
      }
      if (recommendationsList) {
        recommendationsList.textContent = "";
      }
      if (resultMeta) {
        resultMeta.textContent = "";
      }
      if (resultSummary) {
        resultSummary.textContent = "";
      }
      if (impersonationBox) {
        impersonationBox.hidden = true;
      }
      if (impersonationText) {
        impersonationText.textContent = "";
      }
      if (scoreDisclaimer) {
        scoreDisclaimer.textContent = "";
      }
      if (riskMeterFill) {
        riskMeterFill.style.width = "0%";
      }
      if (riskMeterTrack) {
        riskMeterTrack.setAttribute("aria-valuenow", "0");
      }
    }

    function renderAssessmentResult(data, submittedContext) {
      if (!resultSection || !riskSummaryCard) {
        return;
      }

      riskSummaryCard.classList.remove("risk-low", "risk-potential", "risk-high");
      riskSummaryCard.classList.add("risk-" + data.risk_category);

      var badgeInfo = getCategoryBadgeVisuals(data.risk_category, data.risk_label);
      if (resultCategoryBadge) {
        resultCategoryBadge.className = badgeInfo.className;
        resultCategoryBadge.textContent = badgeInfo.text;
      }

      if (resultMeta) {
        var metaParts = [];
        if (submittedContext && submittedContext.company_name) {
          metaParts.push("Company: " + submittedContext.company_name);
        }
        if (submittedContext && submittedContext.internship_role) {
          metaParts.push("Role: " + submittedContext.internship_role);
        }
        if (typeof data.timestamp === "string" && data.timestamp) {
          metaParts.push("Evaluated: " + data.timestamp);
        }
        if (typeof data.assessment_id === "string" && data.assessment_id) {
          metaParts.push("ID: " + data.assessment_id);
        }
        resultMeta.textContent = metaParts.join(" | ");
      }

      var clampedScore = Math.max(0, Math.min(100, Math.round(data.risk_score)));
      if (resultRiskScore) {
        resultRiskScore.textContent = String(clampedScore);
      }
      if (riskMeterTrack) {
        riskMeterTrack.setAttribute("aria-valuenow", String(clampedScore));
      }
      if (riskMeterFill) {
        riskMeterFill.style.width = clampedScore + "%";
      }

      if (resultSummary) {
        resultSummary.textContent = data.summary;
      }

      if (impersonationBox && impersonationText) {
        if (typeof data.impersonation_notice === "string" && data.impersonation_notice.trim()) {
          impersonationText.textContent = data.impersonation_notice;
          impersonationBox.hidden = false;
        } else {
          impersonationText.textContent = "";
          impersonationBox.hidden = true;
        }
      }

      if (scoreDisclaimer) {
        scoreDisclaimer.textContent = data.score_disclaimer;
      }

      if (pillarsGrid) {
        pillarsGrid.textContent = "";
        var cards = buildPillarCards(activeDoc, data.verification_pillars);
        for (var i = 0; i < cards.length; i += 1) {
          pillarsGrid.appendChild(cards[i]);
        }
      }

      if (warningsContainer) {
        renderWarningIndicators(activeDoc, warningsContainer, data.warning_indicators);
      }

      if (suppressedDetails && suppressedCount && suppressedList) {
        renderSuppressedIndicators(
          activeDoc,
          suppressedDetails,
          suppressedCount,
          suppressedList,
          data.suppressed_indicators
        );
      }

      if (unverifiedList) {
        renderUnverifiedChecks(activeDoc, unverifiedList, data.unverified_checks);
      }

      if (recommendationsList) {
        renderRecommendations(activeDoc, recommendationsList, data.recommendations);
      }

      resultSection.hidden = false;
      if (typeof resultSection.scrollIntoView === "function") {
        resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
      }
      if (typeof riskSummaryCard.focus === "function") {
        riskSummaryCard.focus();
      }
      announceStatus(
        "Assessment completed. Overall risk score is " +
          clampedScore +
          " out of 100, categorized as " +
          data.risk_label +
          ". Results displayed below."
      );
    }

    function setSubmittingState(isLoading) {
      state.isSubmitting = isLoading;
      if (fieldsWrapper) {
        fieldsWrapper.disabled = isLoading;
      }
      if (submitBtn) {
        submitBtn.disabled = isLoading;
        submitBtn.setAttribute("aria-busy", isLoading ? "true" : "false");
      }
      if (clearFormBtn) {
        clearFormBtn.disabled = isLoading;
      }
      if (submitSpinner) {
        submitSpinner.hidden = !isLoading;
      }
      if (submitBtnText) {
        submitBtnText.textContent = isLoading
          ? "Analyzing offer credibility and checking verification signals..."
          : "Check internship credibility";
      }
    }

    function resetEntireForm(scrollToTop) {
      if (state.isSubmitting) {
        return;
      }
      form.reset();
      var radios = form.querySelectorAll('input[type="radio"]');
      for (var i = 0; i < radios.length; i += 1) {
        radios[i].checked = false;
      }
      syncSegmentedClasses();
      collapseAndClearConditionalPayment();
      clearAllFieldErrors();
      clearApiError();
      updateOfferCounter();
      hideAndClearResults();

      var companyInput = activeDoc.getElementById("company_name");
      if (scrollToTop && typeof root.scrollTo === "function") {
        root.scrollTo({ top: 0, behavior: "smooth" });
      }
      if (companyInput && typeof companyInput.focus === "function") {
        companyInput.focus();
      }
      announceStatus("Form cleared. All fields have been reset.");
    }

    async function handleFormSubmit(event) {
      event.preventDefault();
      if (state.isSubmitting) {
        return;
      }

      clearApiError();
      clearAllFieldErrors();

      var values = readFormValues();
      var validation = validateFormValues(values);
      if (!validation.isValid) {
        applyFieldErrors(validation.fieldErrors);
        focusFirstInvalidField(validation.fieldErrors);
        announceStatus("Form contains validation errors. Please review the highlighted fields.");
        return;
      }

      var payload = buildRequestPayload(values);
      if (!activeFetch) {
        showApiError(
          "Unable to Complete Assessment",
          "Browser network interface is unavailable. Your entered information has been preserved."
        );
        return;
      }

      setSubmittingState(true);
      announceStatus("Assessment in progress. Analyzing offer text and checking verification signals.");

      var controller = typeof AbortController === "function" ? new AbortController() : null;
      var timeoutId = controller
        ? setTimeout(function () {
            controller.abort();
          }, REQUEST_TIMEOUT_MS)
        : null;

      try {
        var fetchOptions = {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify(payload),
        };
        if (controller) {
          fetchOptions.signal = controller.signal;
        }

        var response = await activeFetch(API_ASSESS_ENDPOINT, fetchOptions);
        var parsedJson = null;
        var jsonValid = true;
        try {
          parsedJson = await response.json();
        } catch (_parseErr) {
          jsonValid = false;
        }

        if (!response.ok) {
          hideAndClearResults();
          var errInfo = formatErrorFromResponse(response.status, jsonValid ? parsedJson : null);
          if (errInfo.fieldErrors && Object.keys(errInfo.fieldErrors).length > 0) {
            applyFieldErrors(errInfo.fieldErrors);
            focusFirstInvalidField(errInfo.fieldErrors);
          }
          showApiError(errInfo.title, errInfo.message);
          announceStatus("Assessment failed: " + errInfo.message);
          if (!errInfo.fieldErrors && apiErrorBanner && typeof apiErrorBanner.focus === "function") {
            apiErrorBanner.focus();
          }
          return;
        }

        if (!jsonValid || !validateApiResultShape(parsedJson)) {
          hideAndClearResults();
          showApiError(
            "Unexpected Response",
            "Received a malformed or incomplete response from the assessment service. Your entered information has been preserved. Please try again."
          );
          announceStatus("Assessment failed due to an unexpected server response.");
          return;
        }

        renderAssessmentResult(parsedJson, {
          company_name: payload.company_name,
          internship_role: payload.internship_role,
        });
      } catch (_networkErr) {
        hideAndClearResults();
        showApiError(
          "Unable to Complete Assessment",
          "Unable to reach the assessment server right now. Your entered information has been preserved. Please try submitting again."
        );
        announceStatus("Assessment failed because the server could not be reached.");
      } finally {
        if (timeoutId !== null) {
          clearTimeout(timeoutId);
        }
        setSubmittingState(false);
      }
    }

    // Bind field input & blur handlers
    for (var idx = 0; idx < textFieldIds.length; idx += 1) {
      (function (fieldId) {
        var el = activeDoc.getElementById(fieldId);
        if (!el) {
          return;
        }
        el.addEventListener("input", function () {
          clearFieldError(fieldId);
          clearApiError();
          if (fieldId === "offer_text") {
            updateOfferCounter();
          }
        });
        el.addEventListener("change", function () {
          clearFieldError(fieldId);
          clearApiError();
        });
        if (requiredBlurFields.indexOf(fieldId) !== -1) {
          el.addEventListener("blur", function (blurEvent) {
            if (blurEvent && blurEvent.relatedTarget === clearFormBtn) {
              return;
            }
            var currentValues = readFormValues();
            var errorMsg = validateSingleField(fieldId, currentValues);
            if (errorMsg) {
              setFieldError(fieldId, errorMsg);
            }
          });
        }
      })(textFieldIds[idx]);
    }

    // Bind radio group change & progressive disclosure
    for (var rIdx = 0; rIdx < radioGroupNames.length; rIdx += 1) {
      (function (groupName) {
        var radios = form.querySelectorAll('input[type="radio"][name="' + groupName + '"]');
        for (var k = 0; k < radios.length; k += 1) {
          radios[k].addEventListener("change", function (changeEvent) {
            syncSegmentedClasses();
            clearFieldError(groupName);
            clearApiError();
            if (groupName === "payment_requested" && changeEvent && changeEvent.target) {
              if (changeEvent.target.value === "yes") {
                expandConditionalPayment(true);
              } else {
                collapseAndClearConditionalPayment();
              }
            }
          });
          radios[k].addEventListener("keydown", function (keyEvent) {
            if (keyEvent && keyEvent.key === "Enter") {
              keyEvent.preventDefault();
              if (!keyEvent.target.checked) {
                keyEvent.target.checked = true;
                if (typeof root.Event === "function") {
                  keyEvent.target.dispatchEvent(new root.Event("change", { bubbles: true }));
                }
              }
            }
          });
        }
      })(radioGroupNames[rIdx]);
    }

    // Guarantee initial neutral radio & collapsed conditional state
    syncSegmentedClasses();
    if (getCheckedRadioValue("payment_requested") === "yes") {
      expandConditionalPayment(false);
    } else {
      collapseAndClearConditionalPayment();
    }
    updateOfferCounter();

    form.addEventListener("submit", handleFormSubmit);

    if (clearFormBtn) {
      clearFormBtn.addEventListener("click", function () {
        resetEntireForm(false);
      });
    }

    if (resetAfterResultBtn) {
      resetAfterResultBtn.addEventListener("click", function () {
        resetEntireForm(true);
      });
    }

    if (printReportBtn) {
      printReportBtn.addEventListener("click", function () {
        if (typeof root.print === "function") {
          root.print();
        }
      });
    }

    return {
      readFormValues: readFormValues,
      handleFormSubmit: handleFormSubmit,
      resetEntireForm: resetEntireForm,
      collapseAndClearConditionalPayment: collapseAndClearConditionalPayment,
      expandConditionalPayment: expandConditionalPayment,
      renderAssessmentResult: renderAssessmentResult,
    };
  }

  if (typeof document !== "undefined" && document.readyState !== undefined) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", function () {
        initApp(document);
      });
    } else {
      initApp(document);
    }
  }

  var exportedApi = {
    isValidHostname: isValidHostname,
    isValidWebsiteSyntax: isValidWebsiteSyntax,
    isValidEmailSyntax: isValidEmailSyntax,
    buildRequestPayload: buildRequestPayload,
    validateSingleField: validateSingleField,
    validateFormValues: validateFormValues,
    validateApiResultShape: validateApiResultShape,
    formatErrorFromResponse: formatErrorFromResponse,
    initApp: initApp,
  };

  if (typeof module !== "undefined" && module.exports) {
    module.exports = exportedApi;
  }
  root.InternshipScamDetectorApp = exportedApi;
})(typeof window !== "undefined" ? window : globalThis);
