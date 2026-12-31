"""Test scenario review, editing, deduplication, and approval workflow service."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from models.function_model import FunctionModel
from models.test_case_model import TestCaseModel
from services._scenario_builder import build_manual_scenario_spec
from utils.validators import validate_identifier


def update_test_case_scenario(
    conn: sqlite3.Connection,
    test_case_id: int,
    title: str,
    category: str,
    raw_args: str,
    raw_kwargs: str,
    expected_value_raw: str,
    expected_exception: str,
    actual_behavior_note: str,
    priority: str,
    status: str,
    rationale: str,
) -> None:
    """Update a scenario's inputs, expected output, assertion, and review status."""
    tc = TestCaseModel.get_by_id(conn, test_case_id)
    if not tc:
        raise ValueError(f"Test case {test_case_id} not found.")
    fn = FunctionModel.get_by_id(conn, int(tc["function_id"]))

    spec = build_manual_scenario_spec(
        fn,
        tc["function_name"],
        raw_args,
        raw_kwargs,
        expected_value_raw,
        expected_exception,
        category,
        default_behavior=tc.get("expected_behavior", "Verify behavior"),
    )

    payload = {**spec, "title": title.strip() or tc["title"], "test_function_name": validate_identifier(tc["test_function_name"]), "category": category, "actual_behavior_note": actual_behavior_note.strip(), "priority": priority, "status": status, "rationale": rationale.strip()}
    TestCaseModel.update(conn, test_case_id, payload)


def get_test_quality_metrics(test_cases: list[dict[str, Any]]) -> dict[str, Any]:
    """Compute summary metrics for the Test Quality Analyzer widget."""
    if not test_cases:
        return {"avg_quality": 0, "weak_count": 0, "duplicate_count": 0, "approved_count": 0}
    non_dup = [t for t in test_cases if not t.get("is_duplicate")]
    avg_q = round(sum(int(t.get("assertion_quality_score", 80)) for t in non_dup) / len(non_dup), 1) if non_dup else 0
    return {
        "avg_quality": avg_q,
        "weak_count": sum(1 for t in non_dup if int(t.get("assertion_quality_score", 80)) < 60),
        "duplicate_count": sum(1 for t in test_cases if t.get("is_duplicate")),
        "approved_count": sum(1 for t in non_dup if t.get("status") in ("approved", "edited")),
    }
