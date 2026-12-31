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
