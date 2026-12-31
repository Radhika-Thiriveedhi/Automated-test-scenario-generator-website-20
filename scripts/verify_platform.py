"""Isolated end-to-end platform smoke test for TestForge."""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import create_app
from config import TestingConfig


def run_smoke() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        class SmokeCfg(TestingConfig):
            DATABASE_PATH = base / "smoke.db"
            EXTRACTED_FOLDER = base / "extracted"
            GENERATED_TESTS_FOLDER = base / "generated"
            REPORTS_FOLDER = base / "reports"

        client = create_app(SmokeCfg).test_client()
        r1 = client.post("/api/projects/sample/calculator")
        r2 = client.post("/api/projects/sample/ecommerce")
        assert r1.status_code == 201 and r2.status_code == 201
        p1_id = r1.get_json()["id"]
        assert client.get(f"/api/projects/{p1_id}/diagnostics").status_code == 200
        assert client.get(f"/api/projects/{p1_id}/gap-audit").status_code == 200
        assert client.get(f"/api/projects/{p1_id}/verify-artifacts").status_code == 200
        projs = client.get("/api/projects").get_json()["projects"]
        fns = client.get(f"/api/projects/{p1_id}/functions").get_json()["functions"]
        print(f"smoke_complete=True project_count={len(projs)} function_count={len(fns)}")
    return 0


if __name__ == "__main__":
    sys.exit(run_smoke())
