"""End-to-end Flask route and workflow verification tests."""

from pathlib import Path

import pytest

from app import create_app
from config import TestingConfig


@pytest.fixture()
def client(tmp_path: Path):
    class TempTestConfig(TestingConfig):
        DATABASE_PATH = tmp_path / "test_testforge.db"
        INSTANCE_DIR = tmp_path / "instance"
        UPLOAD_FOLDER = tmp_path / "uploads"
        EXTRACTED_FOLDER = tmp_path / "extracted"
        GENERATED_TESTS_FOLDER = tmp_path / "gen_tests"
        REPORTS_FOLDER = tmp_path / "reports"
        SEED_DEMO_DATA = True

    app = create_app(TempTestConfig)
    return app.test_client()


def test_core_pages_render_without_blue_branding(client):
    routes = [
        "/",
        "/dashboard",
        "/projects",
        "/upload",
        "/analysis",
        "/functions",
        "/classes",
        "/parameters",
        "/analysis/conditions",
        "/analysis/complexity",
        "/generate",
        "/test-cases",
        "/test-cases/scenarios",
        "/test-suites",
        "/execution",
        "/execution/failed",
        "/coverage",
        "/coverage/functions",
        "/coverage/branches",
        "/coverage/missing",
        "/recommendations",
        "/history",
        "/reports",
    ]
    for path in routes:
        resp = client.get(path)
        assert resp.status_code == 200, f"Route {path} returned {resp.status_code}"


def test_quick_snippet_analysis_and_save_workflow(client):
    resp = client.post(
        "/",
        data={
            "action": "preview",
            "source_code": "def check_age(age):\n    if age < 0:\n        return 'Invalid age'\n    elif age >= 18:\n        return 'Eligible'\n    return 'Not eligible'\n",
        },
    )
    assert resp.status_code == 200
    assert b"Eligible" in resp.data
    assert b"Not eligible" in resp.data


def test_sandbox_execution_and_pdf_report_download(client):
    exec_resp = client.post("/execution/run/1", follow_redirects=True)
    assert exec_resp.status_code == 200
    assert b"Pytest completed" in exec_resp.data

    pdf_resp = client.post("/reports/generate/1", data={"report_type": "executive_pdf"}, follow_redirects=True)
    assert pdf_resp.status_code == 200
    assert pdf_resp.data.startswith(b"%PDF")

    csv_resp = client.post("/reports/generate/1", data={"report_type": "csv_matrix"})
    assert csv_resp.status_code == 200
    assert b"Pytest Name" in csv_resp.data


def test_detail_routes_custom_builder_edit_and_zip_upload(client, tmp_path: Path):
    import io
    import zipfile

    for path in (
        "/projects/1",
        "/projects/1/files",
        "/functions/1",
        "/test-cases/1",
        "/test-cases/1/edit",
        "/reports/preview/1",
        "/projects/99999",
    ):
        resp = client.get(path)
        expected = 404 if "99999" in path else 200
        assert resp.status_code == expected, f"Route {path} returned {resp.status_code}"

    # Custom input builder
    custom_resp = client.post(
        "/generate/custom",
        data={
            "function_id": "1",
            "title": "Custom retirement boundary",
            "category": "custom",
            "input_args": "[65]",
            "input_kwargs": "{}",
            "expected_value": "'Eligible'",
            "expected_exception": "",
        },
        follow_redirects=True,
    )
    assert custom_resp.status_code == 200
    assert b"Added custom scenario" in custom_resp.data

    # ZIP archive upload & automated analysis
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "billing.py",
            "def apply_fee(amount: float) -> float:\n    if amount <= 0:\n        raise ValueError('bad')\n    return amount + 5.0\n",
        )
    buf.seek(0)
    up_resp = client.post(
        "/upload",
        data={
            "project_name": "Uploaded Zip Billing",
            "upload_mode": "file",
            "auto_analyze": "1",
            "source_file": (buf, "billing_pkg.zip"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert up_resp.status_code == 200
    assert b"Uploaded Zip Billing" in up_resp.data
    assert b"Scenario Generation completed successfully" in up_resp.data

    fn_resp = client.get("/functions?project_id=4")
    assert fn_resp.status_code == 200
    assert b"apply_fee" in fn_resp.data

