"""Tests for Stage 6 single-page HTML rendering, static assets, CSS design system, and a11y markup."""

from html.parser import HTMLParser
import re
from pathlib import Path


class _FormStructureParser(HTMLParser):
    """Parse key structural, form, accessibility, and asset tags from index.html."""

    def __init__(self) -> None:
        super().__init__()
        self.landmarks: list[str] = []
        self.headings: list[tuple[str, str]] = []
        self.labels_for: list[str] = []
        self.control_ids: set[str] = set()
        self.inputs: list[dict[str, str | None]] = []
        self.selects: list[dict[str, str | None]] = []
        self.textareas: list[dict[str, str | None]] = []
        self.links: list[dict[str, str | None]] = []
        self.scripts: list[dict[str, str | None]] = []
        self.nav_count = 0
        self.file_input_count = 0
        self.elements_by_id: dict[str, tuple[str, dict[str, str | None]]] = {}
        self.payment_purpose_options: list[str] = []
        self._current_heading_tag: str | None = None
        self._current_heading_parts: list[str] = []
        self._in_payment_purpose = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        el_id = attr_map.get("id")
        if el_id:
            self.elements_by_id[el_id] = (tag, attr_map)

        if tag in ("header", "main", "footer"):
            self.landmarks.append(tag)
        if tag == "nav":
            self.nav_count += 1
        if tag in ("h1", "h2", "h3", "h4"):
            self._current_heading_tag = tag
            self._current_heading_parts = []
        if tag == "label" and attr_map.get("for"):
            self.labels_for.append(attr_map["for"])
        if tag == "input":
            self.inputs.append(attr_map)
            if el_id:
                self.control_ids.add(el_id)
            if attr_map.get("type") == "file":
                self.file_input_count += 1
        if tag == "select":
            self.selects.append(attr_map)
            if el_id:
                self.control_ids.add(el_id)
            if attr_map.get("name") == "payment_purpose":
                self._in_payment_purpose = True
        if tag == "option" and self._in_payment_purpose:
            val = attr_map.get("value")
            if val is not None:
                self.payment_purpose_options.append(val)
        if tag == "textarea":
            self.textareas.append(attr_map)
            if el_id:
                self.control_ids.add(el_id)
        if tag == "link":
            self.links.append(attr_map)
        if tag == "script":
            self.scripts.append(attr_map)

    def handle_data(self, data: str) -> None:
        if self._current_heading_tag:
            self._current_heading_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == self._current_heading_tag:
            self.headings.append((tag, "".join(self._current_heading_parts).strip()))
            self._current_heading_tag = None
            self._current_heading_parts = []
        if tag == "select" and self._in_payment_purpose:
            self._in_payment_purpose = False


def test_index_route_returns_200_html(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.mimetype == "text/html"
    body = resp.get_data(as_text=True)
    assert "Internship Scam Detector" in body
    assert "Academic Prototype" in body
    assert "Check an internship before you apply." in body


def test_index_html_structure_accessibility_and_scope_restrictions(client):
    html = client.get("/").get_data(as_text=True)
    parser = _FormStructureParser()
    parser.feed(html)

    # Single-page semantic landmarks, zero nav bars, zero file uploads
    assert parser.landmarks == ["header", "main", "footer"]
    assert parser.nav_count == 0
    assert parser.file_input_count == 0

    # Chronological headings without skipping levels (H1 -> H2 -> H3)
    heading_tags = [tag for tag, _ in parser.headings]
    assert heading_tags[0] == "h1"
    assert "h2" in heading_tags
    assert "h3" in heading_tags

    # Every label's `for` targets an existing form control ID
    assert parser.labels_for
    for target_id in parser.labels_for:
        assert target_id in parser.control_ids

    # Required, optional, and conditional field names match backend contract exactly
    input_names = {attrs.get("name") for attrs in parser.inputs if attrs.get("name")}
    select_names = {attrs.get("name") for attrs in parser.selects if attrs.get("name")}
    textarea_names = {attrs.get("name") for attrs in parser.textareas if attrs.get("name")}
    all_field_names = input_names | select_names | textarea_names

    expected_fields = {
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
    }
    assert all_field_names == expected_fields

    # Neutral defaults: ZERO radio inputs pre-checked
    radio_inputs = [a for a in parser.inputs if a.get("type") == "radio"]
    assert len(radio_inputs) == 8  # 2 for payment_requested + 3 + 3
    for radio in radio_inputs:
        assert "checked" not in radio

    # Exact payment_requested choices (yes / no only, no not_sure)
    payment_radios = [
        a.get("value") for a in radio_inputs if a.get("name") == "payment_requested"
    ]
    assert payment_radios == ["yes", "no"]

    # Exact credentials_requested choices and Stage 3.1 aligned wording (no blank cheques)
    credentials_radios = [
        a.get("value") for a in radio_inputs if a.get("name") == "credentials_requested"
    ]
    assert credentials_radios == ["yes", "no", "not_sure"]
    assert (
        "Does the recruiter ask for account passwords, OTPs, net banking credentials, "
        "UPI/ATM PINs, or account access codes?"
    ) in html
    assert (
        "Never share login passwords, SMS/email OTPs, banking credentials, "
        "UPI/ATM PINs, or account access codes with a recruiter."
    ) in html
    assert "cheque" not in html.lower()
    assert "blank check" not in html.lower()

    # Exact 6 payment_purpose enum values + blank prompt option
    assert parser.payment_purpose_options == [
        "",
        "registration",
        "training",
        "equipment",
        "certificate",
        "independent_course",
        "other",
    ]

    # Progressive disclosure & result initially hidden
    cond_tag, cond_attrs = parser.elements_by_id["conditional-payment-details"]
    assert cond_tag == "div"
    assert "hidden" in cond_attrs
    assert cond_attrs.get("aria-hidden") == "true"

    res_tag, res_attrs = parser.elements_by_id["assessment-result"]
    assert res_tag == "section"
    assert "hidden" in res_attrs

    # Live regions and skip link present
    assert "a11y-status" in parser.elements_by_id
    assert "api-error-banner" in parser.elements_by_id
    assert 'href="#main-content"' in html

    # No external network requests in stylesheets or scripts
    for link in parser.links:
        href = link.get("href") or ""
        assert not href.startswith("http://") and not href.startswith("https://")
    for script in parser.scripts:
        src = script.get("src") or ""
        assert src.startswith("/static/")


def test_static_css_and_js_served_and_conform_to_standards(client):
    css_resp = client.get("/static/css/styles.css")
    assert css_resp.status_code == 200
    css = css_resp.get_data(as_text=True)

    # Design system light-mode tokens & responsive/print rules
    assert "color-scheme: light;" in css
    for token in ("#153B67", "#2785A6", "#F5F7FA", "#FFFFFF", "#26364A", "#16865B", "#D99A25", "#C93B2B"):
        assert token in css
    assert "@media (max-width: 767px)" in css
    assert "@media (max-width: 1023px) and (min-width: 768px)" in css
    assert "@media print" in css
    assert ":focus-visible" in css
    assert "min-height: 44px" in css
    assert "font-size: 1rem" in css

    # No external CSS imports or dark-mode media queries
    assert "prefers-color-scheme: dark" not in css
    assert "@import url" not in css

    js_resp = client.get("/static/js/app.js")
    assert js_resp.status_code == 200
    js = js_resp.get_data(as_text=True)

    # Privacy, XSS, and architecture safeguards
    assert "/api/assess" in js
    assert "verification_pillars" in js
    assert "localStorage" not in js
    assert "sessionStorage" not in js
    assert "innerHTML" not in js
    assert "console.log" not in js
    assert "eval(" not in js
    assert "document.write" not in js


def test_root_rejects_post_with_json_405(client):
    resp = client.post("/", json={"company_name": "Acme"})
    assert resp.status_code == 405
    assert resp.is_json
    assert resp.get_json()["error"]["code"] == "method_not_allowed"
    assert Path("app/templates/index.html").is_file()
    assert re.search(r"min-height:\s*44px", Path("app/static/css/styles.css").read_text(encoding="utf-8"))


def test_stage_61_guided_wizard_structure_and_initial_state(client):
    html = client.get("/").get_data(as_text=True)
    parser = _FormStructureParser()
    parser.feed(html)

    # Wizard shell is visible initially while result screen is hidden
    wiz_tag, wiz_attrs = parser.elements_by_id["assessment-wizard"]
    assert wiz_tag == "section"
    assert "hidden" not in wiz_attrs

    res_tag, res_attrs = parser.elements_by_id["assessment-result"]
    assert res_tag == "section"
    assert "hidden" in res_attrs

    # Progress indicator and stepper controls
    for req_id in (
        "wizard-card",
        "wizard-heading",
        "wizard-progress",
        "wizard-step-label",
        "wizard-progress-track",
        "wizard-progress-fill",
        "step-nav-1",
        "step-nav-2",
        "step-nav-3",
    ):
        assert req_id in parser.elements_by_id

    _, nav1_attrs = parser.elements_by_id["step-nav-1"]
    _, nav2_attrs = parser.elements_by_id["step-nav-2"]
    _, nav3_attrs = parser.elements_by_id["step-nav-3"]
    assert nav1_attrs.get("aria-current") == "step"
    assert "disabled" not in nav1_attrs
    assert "disabled" in nav2_attrs
    assert "disabled" in nav3_attrs

    # Step 1 visible initially; Steps 2 and 3 hidden initially
    _, step1_attrs = parser.elements_by_id["step-1"]
    _, step2_attrs = parser.elements_by_id["step-2"]
    _, step3_attrs = parser.elements_by_id["step-3"]
    assert "hidden" not in step1_attrs
    assert "hidden" in step2_attrs
    assert "hidden" in step3_attrs

    # Navigation, review, edit, and action controls
    for req_id in (
        "step-1-heading",
        "step-1-next-btn",
        "clear-form-btn",
        "step-2-heading",
        "step-2-back-btn",
        "step-2-next-btn",
        "step-3-heading",
        "step-3-back-btn",
        "submit-btn",
        "submit-btn-text",
        "review-summary-container",
        "review-company-list",
        "review-internship-list",
        "review-offer-text",
        "review-payment-list",
        "review-requests-list",
        "edit-step-1-btn",
        "edit-step-2-internship-btn",
        "edit-step-2-offer-btn",
        "edit-step-2-payment-btn",
        "edit-step-2-requests-btn",
        "result-heading",
        "verification-limitations-panel",
        "limitations-heading",
        "limitations-list",
        "print-report-btn",
        "reset-after-result-btn",
    ):
        assert req_id in parser.elements_by_id

    _, lim_attrs = parser.elements_by_id["verification-limitations-panel"]
    assert "hidden" in lim_attrs

    assert "Generate Assessment" in html

    # Stage 6.1 / 6.1.1 Dedicated Result Screen section ordering:
    # Summary -> Verification Limitations -> Warnings -> Pillars -> Unverified Checks -> Recommendations -> Actions
    summary_pos = html.index('id="risk-summary-card"')
    limitations_pos = html.index('id="verification-limitations-panel"')
    warnings_pos = html.index('id="warnings-container"')
    pillars_pos = html.index('id="pillars-grid"')
    unverified_pos = html.index('id="unverified-list"')
    recommendations_pos = html.index('id="recommendations-list"')
    actions_pos = html.index('id="reset-after-result-btn"')
    assert (
        summary_pos
        < limitations_pos
        < warnings_pos
        < pillars_pos
        < unverified_pos
        < recommendations_pos
        < actions_pos
    )


def test_stage_61_css_wizard_and_result_hierarchy_rules(client):
    css = client.get("/static/css/styles.css").get_data(as_text=True)
    for selector in (
        ".stepper-list",
        ".stepper-btn",
        ".review-dl",
        ".btn-link",
        ".score-number",
        ".limitations-panel",
        ".limitations-list",
        ".status-raw-code",
    ):
        assert selector in css
    assert "#assessment-wizard" in css


def test_all_js_referenced_ids_and_containers_exist_in_html(client):
    html = client.get("/").get_data(as_text=True)
    parser = _FormStructureParser()
    parser.feed(html)

    js = Path("app/static/js/app.js").read_text(encoding="utf-8")
    static_ids = set(re.findall(r'getElementById\("([A-Za-z0-9_-]+)"\)', js))
    assert static_ids
    for el_id in static_ids:
        assert el_id in parser.elements_by_id, f"Missing HTML element id='{el_id}' referenced by app.js"

    for radio_group in ("payment_requested", "credentials_requested", "personal_documents_requested"):
        assert f"{radio_group}-group" in parser.elements_by_id
        assert f"{radio_group}-help" in parser.elements_by_id

    for field in (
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
    ):
        assert f"field-{field}" in parser.elements_by_id
        assert f"{field}-help" in parser.elements_by_id
