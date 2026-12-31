"""Unit and API tests for generator.mutation_readiness."""

from __future__ import annotations

from pathlib import Path

from app import create_app
from config import TestingConfig
from generator.mutation_readiness import (
    rollup_portfolio_mutation_readiness,
    score_function_mutation_defense,
    score_project_mutation_readiness,
)


def test_score_function_mutation_defense_full_vs_partial() -> None:
    fn = {"id": 1, "name": "rate", "qualified_name": "rate", "boundaries": [{}], "exceptions": [{}], "branches": [{}, {}]}
    full_cases = [
        {"category": "positive", "status": "approved", "is_duplicate": 0, "assertion_quality_score": 90},
        {"category": "boundary", "status": "approved", "is_duplicate": 0, "assertion_quality_score": 88},
        {"category": "exception", "status": "approved", "is_duplicate": 0, "assertion_quality_score": 92},
        {"category": "branch", "status": "approved", "is_duplicate": 0, "assertion_quality_score": 85},
    ]
    assert score_function_mutation_defense(fn, full_cases)["mutation_defense_pct"] == 100.0
    assert score_function_mutation_defense(fn, full_cases[:1])["mutation_defense_pct"] < 60.0


def test_score_project_mutation_readiness_tiers() -> None:
    fns = [{"id": 1, "name": "__init__"}, {"id": 2, "name": "run", "boundaries": [], "exceptions": [], "branches": []}]
    res = score_project_mutation_readiness({"id": 10, "name": "Empty"}, fns, [])
    assert res["function_count"] == 1 and res["resilience_tier"] == "Weak"


def test_mutation_readiness_api_routes(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "mut.db"
        EXTRACTED_FOLDER = tmp_path / "ext"
        GENERATED_TESTS_FOLDER = tmp_path / "gen"
        REPORTS_FOLDER = tmp_path / "rep"

    client = create_app(LocalCfg).test_client()
    pid = client.post("/api/projects/sample/calculator").get_json()["id"]
    r_one = client.get(f"/api/projects/{pid}/mutation-readiness")
    assert r_one.status_code == 200 and r_one.get_json()["mutation_readiness"]["function_count"] >= 1
    r_all = client.get("/api/analytics/mutation-readiness")
    assert r_all.status_code == 200 and r_all.get_json()["portfolio"]["project_count"] == 1


def test_mutation_readiness_404(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "mut404.db"

    assert create_app(LocalCfg).test_client().get("/api/projects/99999/mutation-readiness").status_code == 404


def test_rejected_and_duplicate_excluded() -> None:
    fn = {"id": 3, "name": "f", "boundaries": [], "exceptions": [], "branches": []}
    cases = [
        {"category": "positive", "status": "rejected", "is_duplicate": 0},
        {"category": "positive", "status": "approved", "is_duplicate": 1},
    ]
    res = score_function_mutation_defense(fn, cases)
    assert res["scenario_count"] == 0 and res["mutation_defense_pct"] == 0.0


def test_moderate_tier_classification() -> None:
    fn = {"id": 4, "name": "mod", "boundaries": [{}], "exceptions": [], "branches": []}
    res = score_project_mutation_readiness({"id": 2, "name": "ModProj"}, [fn], [{"function_id": 4, "category": "positive", "status": "approved", "is_duplicate": 0}])
    assert res["resilience_tier"] in ("Weak", "Moderate")


def test_portfolio_rollup_ordering() -> None:
    r_weak = {"project_id": 1, "project_name": "WeakP", "mutation_readiness_pct": 25.0, "resilience_tier": "Weak"}
    r_strong = {"project_id": 2, "project_name": "StrongP", "mutation_readiness_pct": 90.0, "resilience_tier": "Strong"}
    out = rollup_portfolio_mutation_readiness([r_strong, r_weak])
    assert out["weak_project_count"] == 1 and out["projects"][0]["project_name"] == "WeakP"


def test_mutation_endpoint_security_headers(tmp_path: Path) -> None:
    class LocalCfg(TestingConfig):
        DATABASE_PATH = tmp_path / "muthdr.db"

    resp = create_app(LocalCfg).test_client().get("/api/analytics/mutation-readiness")
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert "no-store" in (resp.headers.get("Cache-Control") or "")


def test_weakest_functions_list() -> None:
    fns = [{"id": 1, "name": "a", "qualified_name": "a"}, {"id": 2, "name": "b", "qualified_name": "b"}]
    cases = [{"function_id": 2, "category": "positive", "status": "approved", "is_duplicate": 0}]
    res = score_project_mutation_readiness({"id": 1, "name": "P"}, fns, cases)
    assert res["weakest_functions"][0]["qualified_name"] == "a"


def test_empty_mutation_portfolio() -> None:
    res = rollup_portfolio_mutation_readiness([])
    assert res["project_count"] == 0 and res["average_mutation_readiness_pct"] == 0.0


def test_zero_functions_mutation_project() -> None:
    res = score_project_mutation_readiness({"id": 99, "name": "NoFns"}, [], [])
    assert res["mutation_readiness_pct"] == 0.0 and res["weakest_functions"] == []
