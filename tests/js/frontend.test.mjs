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

  const wizardSection = register("section", "assessment-wizard");
  const wizardCard = register("div", "wizard-card", {}, wizardSection);
  register("h2", "wizard-heading", {}, wizardCard);

  const wizardProgress = register("div", "wizard-progress", {}, wizardCard);
  register("span", "wizard-step-label", {}, wizardProgress).textContent = "Step 1 of 3 — Company & Recruiter";
  const progressTrack = register(
    "div",
    "wizard-progress-track",
    { role: "progressbar", "aria-valuenow": "1", "aria-valuemin": "1", "aria-valuemax": "3" },
    wizardProgress
  );
  register("div", "wizard-progress-fill", {}, progressTrack);
  register("button", "step-nav-1", { type: "button", "aria-current": "step" }, wizardProgress);
  register("button", "step-nav-2", { type: "button", disabled: "" }, wizardProgress);
  register("button", "step-nav-3", { type: "button", disabled: "" }, wizardProgress);

  const form = register("form", "assessment-form", {}, wizardCard);
  const fieldsWrapper = register("fieldset", "form-fields-wrapper", {}, form);
  register("div", "a11y-status", { role: "status", "aria-live": "polite" });

  // Step 1
  const step1 = register("section", "step-1", {}, fieldsWrapper);
  register("h3", "step-1-heading", { tabindex: "-1" }, step1);
  for (const id of ["company_name", "company_website", "recruiter_name", "recruiter_email"]) {
    const block = register("div", `field-${id}`, {}, step1);
    register("input", id, { name: id }, block);
  }
  register("button", "clear-form-btn", { type: "button" }, step1);
  register("button", "step-1-next-btn", { type: "button" }, step1);

  // Step 2
  const step2 = register("section", "step-2", { hidden: "" }, fieldsWrapper);
  register("h3", "step-2-heading", { tabindex: "-1" }, step2);
  for (const id of ["internship_role", "duration", "stipend", "offer_text"]) {
    const block = register("div", `field-${id}`, {}, step2);
    const tag = id === "offer_text" ? "textarea" : "input";
    register(tag, id, { name: id }, block);
  }
  register("p", "offer_text-counter", {}, step2);

  const radioSpec = {
    payment_requested: ["yes", "no"],
    credentials_requested: ["yes", "no", "not_sure"],
    personal_documents_requested: ["yes", "no", "not_sure"],
  };
  for (const [groupName, values] of Object.entries(radioSpec)) {
    const groupEl = register("fieldset", `${groupName}-group`, {}, step2);
    const seg = register("div", "", { class: "segmented-group" }, groupEl);
    seg.className = "segmented-group";
    for (const val of values) {
      const labelEl = register("label", "", {}, seg);
      labelEl.className = "segmented-option";
      register("input", `${groupName}_${val}`, { type: "radio", name: groupName, value: val }, labelEl);
    }
  }

  const condPanel = register("div", "conditional-payment-details", { hidden: "", "aria-hidden": "true" }, step2);
  for (const [id, tag] of [
    ["payment_amount", "input"],
    ["payment_purpose", "select"],
    ["payment_purpose_details", "input"],
  ]) {
    const block = register("div", `field-${id}`, {}, condPanel);
    register(tag, id, { name: id }, block);
  }
  register("button", "step-2-back-btn", { type: "button" }, step2);
  register("button", "step-2-next-btn", { type: "button" }, step2);

  // Step 3
  const step3 = register("section", "step-3", { hidden: "" }, fieldsWrapper);
  register("h3", "step-3-heading", { tabindex: "-1" }, step3);
  const reviewContainer = register("div", "review-summary-container", {}, step3);
  register("dl", "review-company-list", {}, reviewContainer);
  register("button", "edit-step-1-btn", { type: "button", "data-edit-step": "1" }, reviewContainer);
  register("dl", "review-internship-list", {}, reviewContainer);
  register("button", "edit-step-2-internship-btn", { type: "button", "data-edit-step": "2" }, reviewContainer);
  register("p", "review-offer-text", {}, reviewContainer);
  register("button", "edit-step-2-offer-btn", { type: "button", "data-edit-step": "2" }, reviewContainer);
  register("dl", "review-payment-list", {}, reviewContainer);
  register("button", "edit-step-2-payment-btn", { type: "button", "data-edit-step": "2" }, reviewContainer);
  register("dl", "review-requests-list", {}, reviewContainer);
  register("button", "edit-step-2-requests-btn", { type: "button", "data-edit-step": "2" }, reviewContainer);

  register("div", "api-error-banner", { hidden: "", role: "alert" }, step3);
  register("button", "step-3-back-btn", { type: "button" }, step3);
  const submitBtn = register("button", "submit-btn", { type: "submit", "aria-busy": "false" }, step3);
  register("span", "submit-spinner", { hidden: "" }, submitBtn);
  register("span", "submit-btn-text", {}, submitBtn).textContent = "Generate Assessment";

  const resultSection = register("section", "assessment-result", { hidden: "" });
  register("h2", "result-heading", { tabindex: "-1" }, resultSection);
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
  const limPanel = register("section", "verification-limitations-panel", { hidden: "" }, resultSection);
  register("h3", "limitations-heading", {}, limPanel);
  register("ul", "limitations-list", {}, limPanel);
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
  assert.ok(htmlContent.includes('id="assessment-wizard"'));
  return doc;
}

function advanceWizardToStep3(doc) {
  doc.getElementById("step-1-next-btn").dispatchEvent({ type: "click" });
  doc.getElementById("step-2-next-btn").dispatchEvent({ type: "click" });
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

  // Per-step validation scoping
  assert.deepEqual(appModule.STEP_FIELDS[1], [
    "company_name",
    "company_website",
    "recruiter_name",
    "recruiter_email",
  ]);
  const step1Empty = appModule.validateStepValues(1, { company_name: "" });
  assert.equal(step1Empty.isValid, false);
  assert.ok(step1Empty.fieldErrors.company_name);
  assert.equal(step1Empty.fieldErrors.offer_text, undefined);

  const step1Valid = appModule.validateStepValues(1, {
    company_name: "TCS",
    company_website: "https://tcs.com",
    recruiter_email: "hr@tcs.com",
  });
  assert.equal(step1Valid.isValid, true);

  const step2Empty = appModule.validateStepValues(2, { company_name: "" });
  assert.equal(step2Empty.isValid, false);
  assert.equal(step2Empty.fieldErrors.company_name, undefined);
  assert.ok(step2Empty.fieldErrors.internship_role);
  assert.ok(step2Empty.fieldErrors.offer_text);
  assert.ok(step2Empty.fieldErrors.payment_requested);
}

// Test 2: Wizard step transitions, conditional payment disclosure/clearing, and validation focus
{
  const doc = buildMockDocumentFromHtml(indexHtml);
  let fetchCalls = 0;
  const controller = appModule.initApp(doc, async () => {
    fetchCalls += 1;
    return { ok: true, status: 200, async json() { return fixtures.low_clean; } };
  });

  // Initial state: Step 1 visible, Steps 2 & 3 hidden, stepper navs 2 & 3 disabled
  assert.equal(doc.getElementById("assessment-wizard").hidden, false);
  assert.equal(doc.getElementById("step-1").hidden, false);
  assert.equal(doc.getElementById("step-2").hidden, true);
  assert.equal(doc.getElementById("step-3").hidden, true);
  assert.equal(doc.getElementById("step-nav-1").getAttribute("aria-current"), "step");
  assert.equal(doc.getElementById("step-nav-2").disabled, true);
  assert.equal(doc.getElementById("step-nav-3").disabled, true);

  // Attempting to advance Step 1 when empty blocks progression and focuses company_name
  doc.getElementById("step-1-next-btn").dispatchEvent({ type: "click" });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.getElementById("step-1").hidden, false);
  assert.equal(doc.getElementById("step-2").hidden, true);
  assert.equal(doc.activeElement.id, "company_name");
  assert.equal(doc.getElementById("company_name").getAttribute("aria-invalid"), "true");
  assert.ok(doc.getElementById("company_name-error"));

  // Attempting to jump directly to Step 2 or Step 3 while Step 1 invalid must remain blocked
  assert.equal(controller.navigateToStep(2), false);
  assert.equal(controller.navigateToStep(3), false);
  assert.equal(doc.getElementById("step-1").hidden, false);

  // Typing clears field error immediately; advance to Step 2 moves focus to step-2-heading
  doc.getElementById("company_name").value = "Tata Consultancy Services Limited";
  doc.getElementById("company_name").dispatchEvent({ type: "input" });
  assert.equal(doc.getElementById("company_name-error"), null);
  assert.equal(doc.getElementById("company_name").getAttribute("aria-invalid"), null);

  doc.getElementById("step-1-next-btn").dispatchEvent({ type: "click" });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.getElementById("step-1").hidden, true);
  assert.equal(doc.getElementById("step-2").hidden, false);
  assert.equal(doc.getElementById("step-3").hidden, true);
  assert.equal(doc.activeElement.id, "step-2-heading");
  assert.equal(doc.getElementById("step-nav-2").disabled, false);
  assert.equal(doc.getElementById("step-nav-2").getAttribute("aria-current"), "step");
  assert.equal(doc.getElementById("step-nav-3").disabled, true);

  // Conditional payment disclosure on Step 2
  const condPanel = doc.getElementById("conditional-payment-details");
  assert.equal(condPanel.hidden, true);
  assert.equal(condPanel.getAttribute("aria-hidden"), "true");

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

  // offer_text counter threshold works on Step 2
  const counterEl = doc.getElementById("offer_text-counter");
  doc.getElementById("offer_text").value = "Short offer text < 30";
  doc.getElementById("offer_text").dispatchEvent({ type: "input" });
  assert.equal(counterEl.classList.contains("is-ready"), false);

  doc.getElementById("offer_text").value = "Substantive offer text with more than thirty characters entered.";
  doc.getElementById("offer_text").dispatchEvent({ type: "input" });
  assert.equal(counterEl.classList.contains("is-ready"), true);

  // Conditional payment validation when payment_requested == yes with missing amount/purpose blocks Step 2 -> Step 3
  noRadio.checked = false;
  yesRadio.checked = true;
  yesRadio.dispatchEvent({ type: "change" });
  doc.getElementById("internship_role").value = "Software Intern";
  doc.getElementById("credentials_requested_no").checked = true;
  doc.getElementById("personal_documents_requested_no").checked = true;

  doc.getElementById("step-2-next-btn").dispatchEvent({ type: "click" });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.getElementById("step-2").hidden, false);
  assert.equal(doc.getElementById("step-3").hidden, true);
  assert.ok(doc.getElementById("payment_amount-error"));
  assert.ok(doc.getElementById("payment_purpose-error"));
  assert.equal(doc.activeElement.id, "payment_amount");

  // Fill valid conditional payment fields -> advance to Step 3 review -> submit includes them
  let capturedPaidPayload = null;
  const paidDoc = buildMockDocumentFromHtml(indexHtml);
  const paidCtrl = appModule.initApp(paidDoc, async (_url, opts) => {
    capturedPaidPayload = JSON.parse(opts.body);
    return { ok: true, status: 200, async json() { return fixtures.high_fee_and_webmail; } };
  });
  paidDoc.getElementById("company_name").value = "Tata Consultancy Services Limited";
  paidDoc.getElementById("step-1-next-btn").dispatchEvent({ type: "click" });
  paidDoc.getElementById("internship_role").value = "Software Intern";
  paidDoc.getElementById("offer_text").value = "Substantive offer text with more than thirty characters entered.";
  paidDoc.getElementById("payment_requested_yes").checked = true;
  paidDoc.getElementById("payment_requested_yes").dispatchEvent({ type: "change" });
  paidDoc.getElementById("payment_amount").value = "₹2,500";
  paidDoc.getElementById("payment_purpose").value = "registration";
  paidDoc.getElementById("payment_purpose_details").value = "Mandatory training kit";
  paidDoc.getElementById("credentials_requested_no").checked = true;
  paidDoc.getElementById("personal_documents_requested_no").checked = true;
  paidDoc.getElementById("step-2-next-btn").dispatchEvent({ type: "click" });

  assert.equal(paidDoc.getElementById("step-3").hidden, false);
  assert.equal(paidDoc.getElementById("step-nav-3").disabled, false);
  assert.ok(paidDoc.getElementById("review-payment-list").textContent.includes("₹2,500"));
  assert.ok(paidDoc.getElementById("review-payment-list").textContent.includes("Mandatory training kit"));

  await paidCtrl.handleFormSubmit({ preventDefault() {} });
  assert.equal(capturedPaidPayload.payment_requested, "yes");
  assert.equal(capturedPaidPayload.payment_amount, "₹2,500");
  assert.equal(capturedPaidPayload.payment_purpose, "registration");
  assert.equal(capturedPaidPayload.payment_purpose_details, "Mandatory training kit");

  // Required field blur shows error unless blurring onto Clear Form button (on Step 1)
  doc.getElementById("step-2-back-btn").dispatchEvent({ type: "click" });
  assert.equal(doc.getElementById("step-1").hidden, false);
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

// Test 3: End-to-end rendering for all 3 real API risk categories, dedicated result view, XSS, and Step 1 reset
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

    advanceWizardToStep3(doc);
    assert.equal(doc.getElementById("step-3").hidden, false);

    await controller.handleFormSubmit({ preventDefault() {} });

    assert.equal(capturedRequest.url, "/api/assess");
    assert.equal(capturedRequest.opts.method, "POST");
    assert.equal(capturedRequest.opts.headers["Content-Type"], "application/json");
    const sentJson = JSON.parse(capturedRequest.opts.body);
    assert.equal("payment_amount" in sentJson, false);

    // Dedicated result view hides wizard completely and reveals result section
    const wizSec = doc.getElementById("assessment-wizard");
    const resSec = doc.getElementById("assessment-result");
    assert.equal(wizSec.hidden, true);
    assert.equal(resSec.hidden, false);
    assert.equal(doc.getElementById("verification-limitations-panel").hidden, false);
    assert.ok(doc.getElementById("limitations-list").children.length >= 1);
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

    // Print + Assess Another Offer returns cleanly to Step 1
    doc.getElementById("print-report-btn").dispatchEvent({ type: "click" });
    assert.equal(printCalled, true);

    doc.getElementById("reset-after-result-btn").dispatchEvent({ type: "click" });
    assert.equal(resSec.hidden, true);
    assert.equal(doc.getElementById("verification-limitations-panel").hidden, true);
    assert.equal(doc.getElementById("limitations-list").children.length, 0);
    assert.equal(wizSec.hidden, false);
    assert.equal(doc.getElementById("step-1").hidden, false);
    assert.equal(doc.getElementById("step-2").hidden, true);
    assert.equal(doc.getElementById("step-3").hidden, true);
    assert.equal(doc.getElementById("step-nav-2").disabled, true);
    assert.equal(doc.getElementById("step-nav-3").disabled, true);
    assert.equal(doc.getElementById("company_name").value, "");
    assert.equal(doc.getElementById("payment_requested_no").checked, false);
  }
}

// Test 4: Domain mismatch & DERIVED_FROM_SUBMITTED_INPUT rendering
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
  advanceWizardToStep3(doc);
  await controller.handleFormSubmit({ preventDefault() {} });

  const warnText = doc.getElementById("warnings-container").textContent;
  assert.ok(warnText.includes("DERIVED_FROM_SUBMITTED_INPUT"));
}

// Test 5: Loading lock, duplicate submission prevention, HTTP 400/404/405/413/415/500 & malformed responses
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
  advanceWizardToStep3(doc);

  const p1 = controller.handleFormSubmit({ preventDefault() {} });
  // Duplicate click while first request in flight must be ignored
  const p2 = controller.handleFormSubmit({ preventDefault() {} });

  assert.equal(fetchCount, 1);
  assert.equal(doc.getElementById("submit-btn").disabled, true);
  assert.equal(doc.getElementById("step-3-back-btn").disabled, true);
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

  assert.equal(doc.getElementById("submit-btn").disabled, false);
  assert.equal(doc.getElementById("step-3-back-btn").disabled, false);
  assert.equal(doc.getElementById("assessment-wizard").hidden, false);
  assert.equal(doc.getElementById("step-3").hidden, false);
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
    advanceWizardToStep3(errDoc);

    await errCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(errDoc.getElementById("assessment-wizard").hidden, false);
    assert.equal(errDoc.getElementById("step-3").hidden, false);
    assert.equal(errDoc.getElementById("assessment-result").hidden, true);
    assert.ok(errDoc.getElementById("api-error-banner").textContent.includes(expectedSnippet));
    assert.equal(errDoc.getElementById("company_name").value, "Acme Corp");
  }

  // Network exception hides prior result cleanly, stays on Step 3, and preserves inputs
  {
    const netDoc = buildMockDocumentFromHtml(indexHtml);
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
    advanceWizardToStep3(netDoc);

    await netCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(netDoc.getElementById("assessment-wizard").hidden, false);
    assert.equal(netDoc.getElementById("step-3").hidden, false);
    assert.equal(netDoc.getElementById("assessment-result").hidden, true);
    assert.equal(netDoc.getElementById("api-error-banner").hidden, false);
    assert.equal(netDoc.getElementById("company_name").value, "Preserved Co");
  }

  // Malformed JSON or broken 200 payload must never fabricate a result and keeps Step 3 intact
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
    advanceWizardToStep3(badDoc);

    await badCtrl.handleFormSubmit({ preventDefault() {} });
    assert.equal(badDoc.getElementById("assessment-wizard").hidden, false);
    assert.equal(badDoc.getElementById("step-3").hidden, false);
    assert.equal(badDoc.getElementById("assessment-result").hidden, true);
    assert.equal(badDoc.getElementById("api-error-banner").hidden, false);
  }
}

// Test 6: Stage 6.1 non-premature Enter submit, Back/Edit answer preservation, and payment clear on return
{
  const doc = buildMockDocumentFromHtml(indexHtml);
  let fetchCalls = 0;
  let lastSent = null;
  const controller = appModule.initApp(doc, async (_url, opts) => {
    fetchCalls += 1;
    lastSent = JSON.parse(opts.body);
    return { ok: true, status: 200, async json() { return fixtures.low_clean; } };
  });

  // Submitting (e.g. Enter key) on Step 1 advances to Step 2 rather than calling /api/assess
  doc.getElementById("company_name").value = "Infosys Limited";
  await controller.handleFormSubmit({ preventDefault() {} });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.getElementById("step-2").hidden, false);

  // Submitting on Step 2 advances to Step 3 rather than calling /api/assess
  doc.getElementById("internship_role").value = "Systems Intern";
  doc.getElementById("offer_text").value =
    "Selected for Systems Intern role with formal technical screening and onboarding.";
  doc.getElementById("payment_requested_yes").checked = true;
  doc.getElementById("payment_requested_yes").dispatchEvent({ type: "change" });
  doc.getElementById("payment_amount").value = "₹1,500";
  doc.getElementById("payment_purpose").value = "training";
  doc.getElementById("credentials_requested_no").checked = true;
  doc.getElementById("personal_documents_requested_no").checked = true;

  await controller.handleFormSubmit({ preventDefault() {} });
  assert.equal(fetchCalls, 0);
  assert.equal(doc.getElementById("step-3").hidden, false);
  assert.ok(doc.getElementById("review-company-list").textContent.includes("Infosys Limited"));
  assert.ok(doc.getElementById("review-payment-list").textContent.includes("₹1,500"));

  // Step 3 Edit Step 1 preserves all answers
  doc.getElementById("edit-step-1-btn").dispatchEvent({ type: "click" });
  assert.equal(doc.getElementById("step-1").hidden, false);
  assert.equal(doc.activeElement.id, "step-1-heading");
  doc.getElementById("company_name").value = "Infosys Technologies";

  // Jump straight back to Step 3 via unlocked stepper nav once valid or Next buttons
  doc.getElementById("step-1-next-btn").dispatchEvent({ type: "click" });
  assert.equal(doc.getElementById("internship_role").value, "Systems Intern");
  assert.equal(doc.getElementById("payment_amount").value, "₹1,500");

  doc.getElementById("step-2-next-btn").dispatchEvent({ type: "click" });
  assert.ok(doc.getElementById("review-company-list").textContent.includes("Infosys Technologies"));

  // Step 3 Edit Payment clears conditional values cleanly if changed back to "no"
  doc.getElementById("edit-step-2-payment-btn").dispatchEvent({ type: "click" });
  assert.equal(doc.getElementById("step-2").hidden, false);
  doc.getElementById("payment_requested_yes").checked = false;
  doc.getElementById("payment_requested_no").checked = true;
  doc.getElementById("payment_requested_no").dispatchEvent({ type: "change" });
  doc.getElementById("step-2-next-btn").dispatchEvent({ type: "click" });

  assert.equal(doc.getElementById("review-payment-list").textContent.includes("₹1,500"), false);
  await controller.handleFormSubmit({ preventDefault() {} });
  assert.equal(fetchCalls, 1);
  assert.equal(lastSent.company_name, "Infosys Technologies");
  assert.equal("payment_amount" in lastSent, false);
  assert.equal("payment_purpose" in lastSent, false);
}

// Test 7: Stage 6.1.1 Verification Limitations panel & Student-Friendly Verification Statuses
{
  // 7a. Direct status mapping parity checks + unrelated status preservation
  const expectedMappings = [
    ["NOT_FOUND_IN_REFERENCE_DATASET", "Not listed in our reference dataset"],
    ["NOT_VERIFIED", "Authenticity not verified"],
    ["NOT_PROVIDED", "Information not provided"],
    ["UNABLE_TO_ASSESS", "Unable to assess"],
    ["NOT_COMPARABLE", "Cannot compare with available information"],
  ];
  for (const [rawCode, friendlyText] of expectedMappings) {
    assert.equal(appModule.VERIFICATION_STATUS_LABELS[rawCode], friendlyText);
    const resolved = appModule.getFriendlyVerificationStatus(rawCode);
    assert.equal(resolved.raw, rawCode);
    assert.equal(resolved.display, friendlyText);
    assert.equal(resolved.isMapped, true);
  }
  const unmapped = appModule.getFriendlyVerificationStatus("CUSTOM_UNRELATED_STATUS");
  assert.equal(unmapped.display, "CUSTOM_UNRELATED_STATUS");
  assert.equal(unmapped.isMapped, false);

  // 7b. Missing recruiter email (real backend fixture) -> limitation visible, raw unchanged, score/warnings untouched
  {
    const doc = buildMockDocumentFromHtml(indexHtml);
    const payloadSnapshot = JSON.stringify(fixtures.missing_recruiter_email);
    const controller = appModule.initApp(doc, async () => ({
      ok: true,
      status: 200,
      async json() {
        return fixtures.missing_recruiter_email;
      },
    }));
    doc.getElementById("company_name").value = "Infosys Limited";
    doc.getElementById("company_website").value = "https://www.infosys.com";
    doc.getElementById("internship_role").value = "Systems Engineering Intern";
    doc.getElementById("offer_text").value =
      "We invite you to join the Systems Engineering Intern program after completing our technical screening rounds.";
    doc.getElementById("payment_requested_no").checked = true;
    doc.getElementById("credentials_requested_no").checked = true;
    doc.getElementById("personal_documents_requested_no").checked = true;
    advanceWizardToStep3(doc);
    await controller.handleFormSubmit({ preventDefault() {} });

    // Raw API response must remain completely unmutated
    assert.equal(JSON.stringify(fixtures.missing_recruiter_email), payloadSnapshot);
    assert.equal(doc.getElementById("result-risk-score").textContent, String(fixtures.missing_recruiter_email.risk_score));
    assert.equal(doc.getElementById("warnings-container").textContent.includes("No defined warning indicators"), true);

    const limPanel = doc.getElementById("verification-limitations-panel");
    const limList = doc.getElementById("limitations-list");
    assert.equal(limPanel.hidden, false);
    const limText = limList.textContent;
    assert.ok(limText.includes("Recruiter email was not provided"));
    assert.ok(limText.includes("Website authenticity and corporate ownership were not verified"));
    assert.equal(limText.includes("Company not found in the local reference dataset"), false);
    assert.equal(limText.toLowerCase().includes("fraud"), false);

    const pillarsText = doc.getElementById("pillars-grid").textContent;
    assert.ok(pillarsText.includes("Authenticity not verified"));
    assert.ok(pillarsText.includes("Information not provided"));
    assert.ok(pillarsText.includes("Cannot compare with available information"));
    assert.ok(pillarsText.includes("NOT_VERIFIED"));
    assert.ok(pillarsText.includes("NOT_PROVIDED"));
    assert.ok(pillarsText.includes("NOT_COMPARABLE"));
  }

  // 7c. Company not found + multiple overlapping limitations (real backend potential fixture) -> deduplicated & friendly
  {
    const doc = buildMockDocumentFromHtml(indexHtml);
    const payloadSnapshot = JSON.stringify(fixtures.potential_fee_text);
    const controller = appModule.initApp(doc, async () => ({
      ok: true,
      status: 200,
      async json() {
        return fixtures.potential_fee_text;
      },
    }));
    doc.getElementById("company_name").value = "Unknown Venture Pvt Ltd";
    doc.getElementById("internship_role").value = "Web Developer Intern";
    doc.getElementById("offer_text").value =
      "Congratulations! You must pay a registration fee of Rs 1,500 to confirm your seat for the internship training program.";
    doc.getElementById("payment_requested_no").checked = true;
    doc.getElementById("credentials_requested_not_sure").checked = true;
    doc.getElementById("personal_documents_requested_no").checked = true;
    advanceWizardToStep3(doc);
    await controller.handleFormSubmit({ preventDefault() {} });

    assert.equal(JSON.stringify(fixtures.potential_fee_text), payloadSnapshot);
    assert.equal(doc.getElementById("result-risk-score").textContent, String(fixtures.potential_fee_text.risk_score));

    const limItems = doc.getElementById("limitations-list").children.map((li) => li.textContent);
    assert.ok(limItems.some((txt) => txt.includes("Company not found in the local reference dataset")));
    assert.ok(limItems.some((txt) => txt.includes("Website authenticity and corporate ownership were not verified")));
    assert.ok(limItems.some((txt) => txt.includes("Recruiter email was not provided")));
    assert.ok(limItems.some((txt) => txt.includes("inconclusive")));
    // Zero duplicate messages even when pillars + unverified_checks overlap
    assert.equal(new Set(limItems).size, limItems.length);

    const pillarsText = doc.getElementById("pillars-grid").textContent;
    assert.ok(pillarsText.includes("Not listed in our reference dataset"));
    assert.ok(pillarsText.includes("NOT_FOUND_IN_REFERENCE_DATASET"));

    const unverifiedText = doc.getElementById("unverified-list").textContent;
    assert.ok(unverifiedText.includes("Information not provided"));
    assert.ok(unverifiedText.includes("Not available in offline screening"));
    assert.ok(unverifiedText.includes("Inconclusive (needs confirmation)"));
    assert.ok(unverifiedText.includes("NOT_PROVIDED"));
    assert.ok(unverifiedText.includes("UNAVAILABLE"));

    // Unavailable/unverified checks must never be moved into warning indicators
    const warnText = doc.getElementById("warnings-container").textContent;
    assert.equal(warnText.includes("NOT_FOUND_IN_REFERENCE_DATASET"), false);
    assert.equal(warnText.includes("website_authenticity"), false);
    assert.equal(warnText.includes("recruiter_employment_status"), false);
  }

  // 7d. Duplicate entries in API unverified_checks deduplicate cleanly; UNABLE_TO_ASSESS renders friendly text
  {
    const doc = buildMockDocumentFromHtml(indexHtml);
    const controller = appModule.initApp(doc, async () => ({ ok: true, status: 200, async json() { return fixtures.low_clean; } }));
    const syntheticDup = {
      risk_score: 0,
      risk_category: "low",
      risk_label: "Low Concern",
      summary: "No warning signals observed.",
      impersonation_notice: null,
      score_disclaimer: "Heuristic risk score.",
      verification_pillars: {
        company_existence: { status: "NOT_FOUND_IN_REFERENCE_DATASET", source: "Local", matched_company_id: null, match_type: null, matched_name: null, official_domains: [], sources: [], details: "Not listed." },
        website_identity: { domain_syntax: "INVALID", hostname: null, domain_relationship: "NOT_COMPARABLE", website_authenticity: "NOT_VERIFIED", details: "Invalid syntax." },
        recruiter_identity: { email_syntax: "INVALID", email_domain: null, provider_classification: "UNABLE_TO_DETERMINE", domain_relationship: "NOT_COMPARABLE", domain_comparison: "Unable to assess", explanations: {}, details: "Invalid email." },
        offer_credibility: { status: "No Red Flags Detected", details: "Clean text." },
      },
      warning_indicators: [],
      unverified_checks: [
        { check: "recruiter_email", status: "UNABLE_TO_ASSESS", reason: "Invalid email syntax." },
        { check: "recruiter_email", status: "UNABLE_TO_ASSESS", reason: "Duplicate entry." },
        { check: "company_website", status: "UNABLE_TO_ASSESS", reason: "Invalid URL." },
        { check: "website_authenticity", status: "UNAVAILABLE", reason: "Offline." },
      ],
      suppressed_indicators: [],
      recommendations: ["Check official channels."],
    };
    controller.renderAssessmentResult(syntheticDup, { company_name: "Test Co", internship_role: "Intern" });

    const limItems = doc.getElementById("limitations-list").children.map((li) => li.textContent);
    assert.equal(new Set(limItems).size, limItems.length);
    assert.equal(limItems.filter((t) => t.toLowerCase().includes("recruiter email")).length, 1);
    assert.ok(doc.getElementById("unverified-list").textContent.includes("Unable to assess"));
    assert.ok(doc.getElementById("unverified-list").textContent.includes("UNABLE_TO_ASSESS"));
  }

  // 7e. Zero limitations cleanly hides the Verification Limitations panel without inventing filler
  {
    const doc = buildMockDocumentFromHtml(indexHtml);
    const controller = appModule.initApp(doc, async () => ({ ok: true, status: 200, async json() { return fixtures.low_clean; } }));
    const fullyClearSynthetic = {
      risk_score: 0,
      risk_category: "low",
      risk_label: "Low Concern",
      summary: "All checks clear.",
      impersonation_notice: null,
      score_disclaimer: "Heuristic score.",
      verification_pillars: {
        company_existence: { status: "LISTED_IN_REFERENCE_DATASET", source: "Local", matched_company_id: "C1", match_type: "exact", matched_name: "TCS", official_domains: [], sources: [], details: "Listed." },
        website_identity: { domain_syntax: "VALID", hostname: "tcs.com", domain_relationship: "STRUCTURALLY_RELATED", website_authenticity: "VERIFIED", details: "Clear." },
        recruiter_identity: { email_syntax: "VALID", email_domain: "tcs.com", provider_classification: "NOT_LISTED_IN_REFERENCE_DATASET", domain_relationship: "STRUCTURALLY_RELATED", domain_comparison: "Corporate alignment", explanations: {}, details: "Aligned." },
        offer_credibility: { status: "No Red Flags Detected", details: "Clean." },
      },
      warning_indicators: [],
      unverified_checks: [],
      suppressed_indicators: [],
      recommendations: ["Proceed normally."],
    };
    controller.renderAssessmentResult(fullyClearSynthetic, { company_name: "TCS", internship_role: "Intern" });
    assert.equal(doc.getElementById("verification-limitations-panel").hidden, true);
    assert.equal(doc.getElementById("limitations-list").children.length, 0);
  }
}

console.log("FRONTEND_JS_TESTS_PASSED");
