import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const fixtures = JSON.parse(fs.readFileSync(0, "utf8"));

class MockClassList {
  constructor() {
    this._set = new Set();
  }
  add(...tokens) {
    for (const t of tokens) {
      if (t) this._set.add(t);
    }
  }
  remove(...tokens) {
    for (const t of tokens) {
      this._set.delete(t);
    }
  }
  contains(token) {
    return this._set.has(token);
  }
  toString() {
    return Array.from(this._set).join(" ");
  }
}

class MockElement {
  constructor(tagName, id = "", attrs = {}) {
    this.tagName = tagName.toUpperCase();
    this.id = id;
    this.attributes = { ...attrs };
    this.children = [];
    this.parentNode = null;
    this.classList = new MockClassList();
    this.style = {};
    this.listeners = {};
    this._textContent = "";
    this.value = attrs.value || "";
    this.checked = false;
    this.disabled = false;
    this.hidden = Object.prototype.hasOwnProperty.call(attrs, "hidden");
    this.name = attrs.name || "";
    this.type = attrs.type || "";
    this.tabIndex = Number(attrs.tabindex || 0);
  }

  get className() {
    return this.classList.toString();
  }

  set className(val) {
    this.classList = new MockClassList();
    for (const token of String(val || "").split(/\s+/)) {
      if (token) this.classList.add(token);
    }
  }

  get textContent() {
    if (this.children.length === 0) {
      return this._textContent;
    }
    return this.children.map((c) => c.textContent).join("");
  }

  set textContent(val) {
    this.children = [];
    this._textContent = val === null || val === undefined ? "" : String(val);
  }

  appendChild(child) {
    if (child.parentNode) {
      const idx = child.parentNode.children.indexOf(child);
      if (idx !== -1) child.parentNode.children.splice(idx, 1);
    }
    child.parentNode = this;
    this.children.push(child);
    return child;
  }

  removeChild(child) {
    const idx = this.children.indexOf(child);
    if (idx !== -1) {
      this.children.splice(idx, 1);
      child.parentNode = null;
    }
    return child;
  }

  setAttribute(name, val) {
    this.attributes[name] = String(val);
    if (name === "hidden") this.hidden = true;
    if (name === "id") this.id = String(val);
  }

  getAttribute(name) {
    return Object.prototype.hasOwnProperty.call(this.attributes, name)
      ? this.attributes[name]
      : null;
  }

  removeAttribute(name) {
    delete this.attributes[name];
    if (name === "hidden") this.hidden = false;
  }

  addEventListener(type, fn) {
    if (!this.listeners[type]) this.listeners[type] = [];
    this.listeners[type].push(fn);
  }

  dispatchEvent(eventObj) {
    const evt = {
      target: this,
      currentTarget: this,
      defaultPrevented: false,
      preventDefault() {
        this.defaultPrevented = true;
      },
      ...eventObj,
    };
    const handlers = this.listeners[eventObj.type] || [];
    for (const h of handlers) {
      h(evt);
    }
    return !evt.defaultPrevented;
  }

  focus() {
    if (this._ownerDocument) {
      this._ownerDocument.activeElement = this;
    }
  }

  scrollIntoView() {
    this._scrolled = true;
  }

  querySelectorAll(selector) {
    const results = [];
    const visit = (node) => {
      for (const child of node.children) {
        if (matchesSelector(child, selector)) {
          results.push(child);
        }
        visit(child);
      }
    };
    visit(this);
    return results;
  }

  querySelector(selector) {
    return this.querySelectorAll(selector)[0] || null;
  }

  reset() {
    const inputs = this.querySelectorAll("input");
    for (const inp of inputs) {
      if (inp.type === "radio") inp.checked = false;
      else inp.value = "";
    }
    for (const sel of this.querySelectorAll("select")) sel.value = "";
    for (const ta of this.querySelectorAll("textarea")) ta.value = "";
  }
}

function matchesSelector(el, selector) {
  if (selector.startsWith(".")) {
    return el.classList.contains(selector.slice(1));
  }
  const radioMatch = selector.match(/^input\[type="radio"\]\[name="([^"]+)"\]$/);
  if (radioMatch) {
    return el.tagName === "INPUT" && el.type === "radio" && el.name === radioMatch[1];
  }
  const tagRadioMatch = selector.match(/^input\[type="radio"\]$/);
  if (tagRadioMatch) {
    return el.tagName === "INPUT" && el.type === "radio";
  }
  return el.tagName.toLowerCase() === selector.toLowerCase();
}

function buildMockDocumentFromHtml(htmlContent) {
  const doc = {
    readyState: "complete",
    activeElement: null,
    _byId: new Map(),
    body: new MockElement("body", "body"),
    createElement(tag) {
      const el = new MockElement(tag);
      el._ownerDocument = doc;
      return el;
    },
    createTextNode(text) {
      const node = {
        tagName: "#TEXT",
        children: [],
        parentNode: null,
        get textContent() {
          return this._val;
        },
        set textContent(v) {
          this._val = String(v);
        },
      };
      node._val = String(text ?? "");
      return node;
    },
    getElementById(id) {
      const find = (node) => {
        if (node.id === id) return node;
        for (const child of node.children || []) {
          const hit = find(child);
          if (hit) return hit;
        }
        return null;
      };
      return find(doc.body);
    },
    addEventListener() {},
  };

  function register(tag, id, attrs = {}, parent = doc.body) {
    const el = new MockElement(tag, id, attrs);
    el._ownerDocument = doc;
    if (id) doc._byId.set(id, el);
    parent.appendChild(el);
    return el;
  }

  const form = register("form", "assessment-form");
  const fieldsWrapper = register("fieldset", "form-fields-wrapper", {}, form);
  register("div", "a11y-status", { role: "status", "aria-live": "polite" });
  register("div", "api-error-banner", { hidden: "", role: "alert" }, form);

  const textFieldIds = [
    "company_name",
    "company_website",
    "recruiter_name",
    "recruiter_email",
    "internship_role",
    "duration",
    "stipend",
    "offer_text",
  ];
  for (const id of textFieldIds) {
    const block = register("div", `field-${id}`, {}, fieldsWrapper);
    const tag = id === "offer_text" ? "textarea" : "input";
    register(tag, id, { name: id }, block);
  }
  register("p", "offer_text-counter", {}, fieldsWrapper);

  const radioSpec = {
    payment_requested: ["yes", "no"],
    credentials_requested: ["yes", "no", "not_sure"],
    personal_documents_requested: ["yes", "no", "not_sure"],
  };
  for (const [groupName, values] of Object.entries(radioSpec)) {
    const groupEl = register("fieldset", `${groupName}-group`, {}, fieldsWrapper);
    const seg = register("div", "", { class: "segmented-group" }, groupEl);
    seg.className = "segmented-group";
    for (const val of values) {
      const labelEl = register("label", "", {}, seg);
      labelEl.className = "segmented-option";
      register("input", `${groupName}_${val}`, { type: "radio", name: groupName, value: val }, labelEl);
    }
  }

  const condPanel = register("div", "conditional-payment-details", { hidden: "", "aria-hidden": "true" }, fieldsWrapper);
  for (const [id, tag] of [
    ["payment_amount", "input"],
    ["payment_purpose", "select"],
    ["payment_purpose_details", "input"],
  ]) {
    const block = register("div", `field-${id}`, {}, condPanel);
    register(tag, id, { name: id }, block);
  }

  const submitBtn = register("button", "submit-btn", { type: "submit", "aria-busy": "false" }, form);
  register("span", "submit-spinner", { hidden: "" }, submitBtn);
  register("span", "submit-btn-text", {}, submitBtn).textContent = "Check internship credibility";
  register("button", "clear-form-btn", { type: "button" }, form);

  const resultSection = register("section", "assessment-result", { hidden: "" });
  register("article", "risk-summary-card", { tabindex: "-1" }, resultSection);
  register("span", "result-category-badge", {}, resultSection);
  register("div", "result-meta", {}, resultSection);
  register("span", "result-risk-score", {}, resultSection);
  register("div", "risk-meter-track", { "aria-valuenow": "0" }, resultSection);
  register("div", "risk-meter-fill", {}, resultSection);
  register("p", "result-summary", {}, resultSection);
  const impBox = register("div", "result-impersonation-notice", { hidden: "" }, resultSection);
  register("p", "impersonation-notice-text", {}, impBox);
  register("p", "result-score-disclaimer", {}, resultSection);
  register("div", "pillars-grid", {}, resultSection);
  register("div", "warnings-container", {}, resultSection);
  const supDetails = register("details", "suppressed-details", { hidden: "" }, resultSection);
  register("span", "suppressed-count", {}, supDetails);
  register("ul", "suppressed-list", {}, supDetails);
  register("ul", "unverified-list", {}, resultSection);
  register("ol", "recommendations-list", {}, resultSection);
  register("button", "print-report-btn", { type: "button" }, resultSection);
  register("button", "reset-after-result-btn", { type: "button" }, resultSection);

  assert.ok(htmlContent.includes('id="assessment-form"'));
  return doc;
}

const appModule = require(path.resolve("app/static/js/app.js"));
const indexHtml = fs.readFileSync(path.resolve("app/templates/index.html"), "utf8");

let printCalled = false;
globalThis.window = globalThis;
globalThis.print = () => {
  printCalled = true;
};

// Test 1: Payload builder, syntax validation parity, and form validation rules
{
  assert.equal(appModule.isValidWebsiteSyntax("https://www.tcs.com/careers"), true);
  assert.equal(appModule.isValidWebsiteSyntax("acmetech.com"), true);
  assert.equal(appModule.isValidWebsiteSyntax("http://127.0.0.1"), false);
  assert.equal(appModule.isValidWebsiteSyntax("ht!tp:///bad"), false);
  assert.equal(appModule.isValidEmailSyntax("priya@tcs.com"), true);
  assert.equal(appModule.isValidEmailSyntax("bad-email"), false);

  const emptyValidation = appModule.validateFormValues({});
  assert.equal(emptyValidation.isValid, false);
  for (const req of [
    "company_name",
    "internship_role",
    "offer_text",
    "payment_requested",
    "credentials_requested",
    "personal_documents_requested",
  ]) {
    assert.ok(emptyValidation.fieldErrors[req], `Missing validation error for ${req}`);
  }

  const noPayPayload = appModule.buildRequestPayload({
    company_name: "  TCS  ",
    company_website: "   ",
    internship_role: "  SDE Intern ",
    offer_text: "We invite you to join as an engineering intern for three months.",
    payment_requested: "no",
    payment_amount: "999",
    payment_purpose: "registration",
    payment_purpose_details: "stale value",
    credentials_requested: "no",
    personal_documents_requested: "yes",
  });
  assert.equal(noPayPayload.company_name, "TCS");
  assert.equal("company_website" in noPayPayload, false);
  assert.equal("payment_amount" in noPayPayload, false);
  assert.equal("payment_purpose" in noPayPayload, false);
  assert.equal("payment_purpose_details" in noPayPayload, false);
  assert.equal(noPayPayload.credentials_requested, "no");

  for (const credChoice of ["yes", "no", "not_sure"]) {
    const built = appModule.buildRequestPayload({
      company_name: "TCS",
      internship_role: "SDE Intern",
      offer_text: "We invite you to join as an engineering intern for three months.",
      payment_requested: "no",
      credentials_requested: credChoice,
      personal_documents_requested: "no",
    });
    assert.equal(built.credentials_requested, credChoice);
  }
}

// Test 2: Conditional payment disclosure, clearing on "no", and client error focus
{
  const doc = buildMockDocumentFromHtml(indexHtml);
  let fetchCalls = 0;
  const controller = appModule.initApp(doc, async () => {
    fetchCalls += 1;
    return { ok: true, status: 200, async json() { return fixtures.low_clean; } };
  });

  const condPanel = doc.getElementById("conditional-payment-details");
  assert.equal(condPanel.hidden, true);
  assert.equal(condPanel.getAttribute("aria-hidden"), "true");

  // Select payment_requested = yes
  const yesRadio = doc.getElementById("payment_requested_yes");
  yesRadio.checked = true;
  yesRadio.dispatchEvent({ type: "change" });
  assert.equal(condPanel.hidden, false);
  assert.equal(condPanel.getAttribute("aria-hidden"), "false");
  assert.equal(doc.activeElement.id, "payment_amount");

  // Populate conditional values then switch to no -> must collapse & clear
  doc.getElementById("payment_amount").value = "₹2,500";
  doc.getElementById("payment_purpose").value = "registration";
  doc.getElementById("payment_purpose_details").value = "Kit charges";

  yesRadio.checked = false;
  const noRadio = doc.getElementById("payment_requested_no");
  noRadio.checked = true;
  noRadio.dispatchEvent({ type: "change" });

  assert.equal(condPanel.hidden, true);
  assert.equal(condPanel.getAttribute("aria-hidden"), "true");
  assert.equal(doc.getElementById("payment_amount").value, "");
  assert.equal(doc.getElementById("payment_purpose").value, "");
  assert.equal(doc.getElementById("payment_purpose_details").value, "");

  // Submit invalid empty form -> blocks fetch and moves focus to first invalid field
  await controller.handleFormSubmit({ preventDefault() {} });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.activeElement.id, "company_name");
  assert.equal(doc.getElementById("company_name").getAttribute("aria-invalid"), "true");
  assert.ok(doc.getElementById("offer_text-error"));

  // Typing clears field error immediately and updates offer_text counter threshold
  doc.getElementById("company_name").value = "Tata Consultancy Services Limited";
  doc.getElementById("company_name").dispatchEvent({ type: "input" });
  assert.equal(doc.getElementById("company_name-error"), null);
  assert.equal(doc.getElementById("company_name").getAttribute("aria-invalid"), null);

  const counterEl = doc.getElementById("offer_text-counter");
  doc.getElementById("offer_text").value = "Short offer text < 30";
  doc.getElementById("offer_text").dispatchEvent({ type: "input" });
  assert.equal(counterEl.classList.contains("is-ready"), false);

  doc.getElementById("offer_text").value = "Substantive offer text with more than thirty characters entered.";
  doc.getElementById("offer_text").dispatchEvent({ type: "input" });
  assert.equal(counterEl.classList.contains("is-ready"), true);

  // Conditional payment validation when payment_requested == yes with missing amount/purpose
  noRadio.checked = false;
  yesRadio.checked = true;
  yesRadio.dispatchEvent({ type: "change" });
  doc.getElementById("internship_role").value = "Software Intern";
  doc.getElementById("credentials_requested_no").checked = true;
  doc.getElementById("personal_documents_requested_no").checked = true;

  await controller.handleFormSubmit({ preventDefault() {} });
  assert.equal(fetchCalls, 0);
  assert.ok(doc.getElementById("payment_amount-error"));
  assert.ok(doc.getElementById("payment_purpose-error"));
  assert.equal(doc.activeElement.id, "payment_amount");

  // Fill valid conditional payment fields and verify JSON request construction includes them
  let capturedPaidPayload = null;
  const paidCtrl = appModule.initApp(doc, async (_url, opts) => {
    capturedPaidPayload = JSON.parse(opts.body);
    return { ok: true, status: 200, async json() { return fixtures.high_fee_and_webmail; } };
  });
  doc.getElementById("payment_amount").value = "₹2,500";
  doc.getElementById("payment_purpose").value = "registration";
  doc.getElementById("payment_purpose_details").value = "Mandatory training kit";
  await paidCtrl.handleFormSubmit({ preventDefault() {} });
  assert.equal(capturedPaidPayload.payment_requested, "yes");
  assert.equal(capturedPaidPayload.payment_amount, "₹2,500");
  assert.equal(capturedPaidPayload.payment_purpose, "registration");
  assert.equal(capturedPaidPayload.payment_purpose_details, "Mandatory training kit");

  // Required field blur shows error unless blurring onto Clear Form button
  doc.getElementById("clear-form-btn").dispatchEvent({ type: "click" });
  assert.equal(doc.getElementById("company_name").value, "");
  doc.getElementById("company_name").dispatchEvent({
    type: "blur",
    relatedTarget: doc.getElementById("clear-form-btn"),
  });
  assert.equal(doc.getElementById("company_name-error"), null);
  doc.getElementById("company_name").dispatchEvent({ type: "blur", relatedTarget: null });
  assert.ok(doc.getElementById("company_name-error"));
}

// Test 3: End-to-end rendering for all 3 real API risk categories, XSS, unverified separation, and reset
{
  for (const [label, apiPayload] of [
    ["low", fixtures.low_clean],
    ["potential", fixtures.potential_fee_text],
    ["high", fixtures.high_fee_and_webmail],
  ]) {
    const doc = buildMockDocumentFromHtml(indexHtml);
    let capturedRequest = null;
    const controller = appModule.initApp(doc, async (url, opts) => {
      capturedRequest = { url, opts };
      return {
        ok: true,
        status: 200,
        async json() {
          return apiPayload;
        },
      };
    });

    doc.getElementById("company_name").value = "<script>alert('xss')</script> TCS";
    doc.getElementById("company_website").value = "https://www.tcs.com";
    doc.getElementById("recruiter_email").value = "hr@gmail.com";
    doc.getElementById("internship_role").value = "Software Engineering Intern";
    doc.getElementById("offer_text").value =
      "We are pleased to offer you the Software Engineering Intern position for three months.";
    doc.getElementById("payment_requested_no").checked = true;
    doc.getElementById("credentials_requested_no").checked = true;
    doc.getElementById("personal_documents_requested_no").checked = true;

    await controller.handleFormSubmit({ preventDefault() {} });

    assert.equal(capturedRequest.url, "/api/assess");
    assert.equal(capturedRequest.opts.method, "POST");
    assert.equal(capturedRequest.opts.headers["Content-Type"], "application/json");
    const sentJson = JSON.parse(capturedRequest.opts.body);
    assert.equal("payment_amount" in sentJson, false);

    const resSec = doc.getElementById("assessment-result");
    assert.equal(resSec.hidden, false);
    assert.equal(doc.getElementById("result-risk-score").textContent, String(apiPayload.risk_score));
    assert.ok(doc.getElementById("risk-summary-card").classList.contains(`risk-${label}`));
    assert.equal(doc.getElementById("pillars-grid").children.length, 4);
    assert.ok(doc.getElementById("result-score-disclaimer").textContent.includes("heuristic"));
    assert.ok(doc.getElementById("unverified-list").children.length >= 2);
    assert.equal(doc.getElementById("suppressed-details").hidden, apiPayload.suppressed_indicators.length === 0);
    assert.equal(doc.body.querySelectorAll("script").length, 0);
    assert.ok(doc.getElementById("result-meta").textContent.includes("<script>alert('xss')</script>"));

    if (apiPayload.impersonation_notice) {
      assert.equal(doc.getElementById("result-impersonation-notice").hidden, false);
    } else {
      assert.equal(doc.getElementById("result-impersonation-notice").hidden, true);
    }

    if (label === "high") {
      const warningsText = doc.getElementById("warnings-container").textContent;
      assert.ok(warningsText.includes("FEE_UPFRONT_DEMAND"));
      assert.ok(warningsText.includes("USER_REPORTED"));
      assert.ok(warningsText.includes("INDEPENDENTLY_VERIFIED"));
      assert.ok(warningsText.includes("Supporting Evidence:"));
      assert.equal(doc.getElementById("suppressed-details").hidden, false);
    }

    // Reset after result + print button
    doc.getElementById("print-report-btn").dispatchEvent({ type: "click" });
    assert.equal(printCalled, true);

    doc.getElementById("reset-after-result-btn").dispatchEvent({ type: "click" });
    assert.equal(resSec.hidden, true);
    assert.equal(doc.getElementById("company_name").value, "");
    assert.equal(doc.getElementById("payment_requested_no").checked, false);
  }
}

// Test 4: Domain mismatch & FINDING_STATUS_DERIVED_FROM_SUBMITTED_INPUT + DETECTED_IN_TEXT rendering
{
  const doc = buildMockDocumentFromHtml(indexHtml);
  const controller = appModule.initApp(doc, async () => ({
    ok: true,
    status: 200,
    async json() {
      return fixtures.domain_mismatch;
    },
  }));
  doc.getElementById("company_name").value = "Acme Corp";
  doc.getElementById("internship_role").value = "Backend Intern";
  doc.getElementById("offer_text").value =
    "You are selected for a backend internship role starting next month with team mentorship.";
  doc.getElementById("payment_requested_no").checked = true;
  doc.getElementById("credentials_requested_no").checked = true;
  doc.getElementById("personal_documents_requested_no").checked = true;
  await controller.handleFormSubmit({ preventDefault() {} });

  const warnText = doc.getElementById("warnings-container").textContent;
  assert.ok(warnText.includes("DERIVED_FROM_SUBMITTED_INPUT"));
}

// Test 5: Loading lock, duplicate submission prevention, HTTP 400/413/415/500 & malformed responses
{
  const doc = buildMockDocumentFromHtml(indexHtml);
  let resolvePending;
  let fetchCount = 0;

  const controller = appModule.initApp(doc, async () => {
    fetchCount += 1;
    return await new Promise((resolve) => {
      resolvePending = resolve;
    });
  });

  doc.getElementById("company_name").value = "Acme Corp";
  doc.getElementById("internship_role").value = "Data Intern";
  doc.getElementById("offer_text").value =
    "Detailed offer narrative for Data Intern role including interviews and responsibilities.";
  doc.getElementById("payment_requested_no").checked = true;
  doc.getElementById("credentials_requested_no").checked = true;
  doc.getElementById("personal_documents_requested_no").checked = true;

  const p1 = controller.handleFormSubmit({ preventDefault() {} });
  // Duplicate click while first request in flight must be ignored
  const p2 = controller.handleFormSubmit({ preventDefault() {} });

  assert.equal(fetchCount, 1);
  assert.equal(doc.getElementById("form-fields-wrapper").disabled, true);
  assert.equal(doc.getElementById("submit-btn").disabled, true);
  assert.equal(doc.getElementById("clear-form-btn").disabled, true);
  assert.equal(doc.getElementById("submit-btn").getAttribute("aria-busy"), "true");
  assert.equal(doc.getElementById("submit-spinner").hidden, false);

  resolvePending({
    ok: false,
    status: 500,
    async json() {
      return { error: { code: "internal_server_error", message: "An internal server error occurred." } };
    },
  });
  await Promise.all([p1, p2]);

  assert.equal(doc.getElementById("form-fields-wrapper").disabled, false);
  assert.equal(doc.getElementById("submit-btn").disabled, false);
  assert.equal(doc.getElementById("assessment-result").hidden, true);
  assert.equal(doc.getElementById("api-error-banner").hidden, false);
  // Preserves user inputs after 500 error
  assert.equal(doc.getElementById("company_name").value, "Acme Corp");

  for (const [status, body, expectedSnippet] of [
    [404, { error: { code: "not_found", message: "The requested resource was not found." } }, "404"],
    [405, { error: { code: "method_not_allowed", message: "The requested method is not allowed." } }, "405"],
    [413, { error: { code: "request_entity_too_large", message: "Payload limit exceeded." } }, "413"],
    [415, { error: { code: "unsupported_media_type", message: "Content-Type must be application/json." } }, "415"],
    [400, { error: { code: "validation_error", message: "Bad input", field_errors: { company_name: "Server invalid" } } }, "Bad input"],
  ]) {
    const errDoc = buildMockDocumentFromHtml(indexHtml);
    const errCtrl = appModule.initApp(errDoc, async () => ({
      ok: false,
      status,
      async json() {
        return body;
      },
    }));
    errDoc.getElementById("company_name").value = "Acme Corp";
    errDoc.getElementById("internship_role").value = "Data Intern";
    errDoc.getElementById("offer_text").value =
      "Detailed offer narrative for Data Intern role including interviews and responsibilities.";
    errDoc.getElementById("payment_requested_no").checked = true;
    errDoc.getElementById("credentials_requested_no").checked = true;
    errDoc.getElementById("personal_documents_requested_no").checked = true;

    await errCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(errDoc.getElementById("assessment-result").hidden, true);
    assert.ok(errDoc.getElementById("api-error-banner").textContent.includes(expectedSnippet));
    assert.equal(errDoc.getElementById("company_name").value, "Acme Corp");
    if (status === 400) {
      assert.equal(errDoc.getElementById("company_name-error").textContent, "Server invalid");
    }
  }

  // Network exception hides prior result cleanly and preserves inputs
  {
    const netDoc = buildMockDocumentFromHtml(indexHtml);
    netDoc.getElementById("assessment-result").hidden = false;
    const netCtrl = appModule.initApp(netDoc, async () => {
      throw new TypeError("Failed to fetch");
    });
    netDoc.getElementById("company_name").value = "Preserved Co";
    netDoc.getElementById("internship_role").value = "Intern";
    netDoc.getElementById("offer_text").value =
      "Detailed offer narrative for Data Intern role including interviews and responsibilities.";
    netDoc.getElementById("payment_requested_no").checked = true;
    netDoc.getElementById("credentials_requested_no").checked = true;
    netDoc.getElementById("personal_documents_requested_no").checked = true;

    await netCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(netDoc.getElementById("assessment-result").hidden, true);
    assert.equal(netDoc.getElementById("api-error-banner").hidden, false);
    assert.equal(netDoc.getElementById("company_name").value, "Preserved Co");
  }

  // Malformed JSON or broken 200 payload must never fabricate a result
  for (const badResponse of [
    { ok: true, status: 200, async json() { throw new SyntaxError("Unexpected token <"); } },
    { ok: true, status: 200, async json() { return { risk_score: 0 }; } },
  ]) {
    const badDoc = buildMockDocumentFromHtml(indexHtml);
    const badCtrl = appModule.initApp(badDoc, async () => badResponse);
    badDoc.getElementById("company_name").value = "Acme Corp";
    badDoc.getElementById("internship_role").value = "Data Intern";
    badDoc.getElementById("offer_text").value =
      "Detailed offer narrative for Data Intern role including interviews and responsibilities.";
    badDoc.getElementById("payment_requested_no").checked = true;
    badDoc.getElementById("credentials_requested_no").checked = true;
    badDoc.getElementById("personal_documents_requested_no").checked = true;

    await badCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(badDoc.getElementById("assessment-result").hidden, true);
    assert.equal(badDoc.getElementById("api-error-banner").hidden, false);
  }
}

console.log("FRONTEND_JS_TESTS_PASSED");
