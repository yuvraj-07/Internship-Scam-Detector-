"""Automated JavaScript and end-to-end Flask-to-Frontend contract tests."""

import json
from pathlib import Path
import shutil
import subprocess


def _post_json(client, payload):
    resp = client.post("/api/assess", json=payload)
    assert resp.status_code == 200, resp.get_data(as_text=True)
    return resp.get_json()


def test_frontend_js_behavior_with_live_backend_payloads(client):
    node_exe = shutil.which("node")
    assert node_exe is not None, "Node.js binary is required to run frontend JS tests"

    fixtures = {
        "low_clean": _post_json(
            client,
            {
                "company_name": "Tata Consultancy Services Limited",
                "company_website": "https://www.tcs.com",
                "recruiter_name": "Ananya Rao",
                "recruiter_email": "ananya@tcs.com",
                "internship_role": "Software Engineering Intern",
                "offer_text": (
                    "We are pleased to invite you to join our engineering team as an intern "
                    "following technical interviews."
                ),
                "payment_requested": "no",
                "credentials_requested": "no",
                "personal_documents_requested": "no",
            },
        ),
        "potential_fee_text": _post_json(
            client,
            {
                "company_name": "Unknown Venture Pvt Ltd",
                "internship_role": "Web Developer Intern",
                "offer_text": (
                    "Congratulations! You must pay a registration fee of Rs 1,500 to confirm "
                    "your seat for the internship training program."
                ),
                "payment_requested": "no",
                "credentials_requested": "not_sure",
                "personal_documents_requested": "no",
            },
        ),
        "high_fee_and_webmail": _post_json(
            client,
            {
                "company_name": "Tata Consultancy Services Limited",
                "company_website": "https://www.tcs.com",
                "recruiter_email": "priya.hr@gmail.com",
                "internship_role": "Software Engineering Intern",
                "offer_text": (
                    "We are pleased to offer you this internship. You must pay Rs 2,500 mandatory "
                    "registration fee before onboarding."
                ),
                "payment_requested": "yes",
                "payment_amount": "₹2,500",
                "payment_purpose": "registration",
                "payment_purpose_details": "Mandatory onboarding registration kit",
                "credentials_requested": "no",
                "personal_documents_requested": "no",
            },
        ),
        "domain_mismatch": _post_json(
            client,
            {
                "company_name": "Acme Tech",
                "company_website": "https://acme.com",
                "recruiter_email": "hiring@agency-example.org",
                "internship_role": "Data Intern",
                "offer_text": (
                    "We invite you to join the Data Intern cohort after completing our interview "
                    "schedule and reviewing your resume."
                ),
                "payment_requested": "no",
                "credentials_requested": "no",
                "personal_documents_requested": "no",
            },
        ),
        "missing_recruiter_email": _post_json(
            client,
            {
                "company_name": "Infosys Limited",
                "company_website": "https://www.infosys.com",
                "internship_role": "Systems Engineering Intern",
                "offer_text": (
                    "We invite you to join the Systems Engineering Intern program after completing "
                    "our technical screening rounds."
                ),
                "payment_requested": "no",
                "credentials_requested": "no",
                "personal_documents_requested": "no",
            },
        ),
    }

    script_path = Path(__file__).resolve().parent / "js" / "frontend.test.mjs"
    project_root = Path(__file__).resolve().parent.parent

    proc = subprocess.run(
        [node_exe, str(script_path)],
        input=json.dumps(fixtures),
        text=True,
        capture_output=True,
        cwd=str(project_root),
        timeout=30,
    )
    assert proc.returncode == 0, f"STDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert "FRONTEND_JS_TESTS_PASSED" in proc.stdout
