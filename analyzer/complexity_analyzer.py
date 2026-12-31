"""Code complexity and maintainability analyzer powered by Radon."""

from __future__ import annotations

from typing import Any

from radon.complexity import cc_rank, cc_visit
from radon.metrics import mi_visit
from radon.raw import analyze as raw_analyze


def _map_risk_level(complexity: int) -> str:
    if complexity <= 5:
        return "Low"
    if complexity <= 10:
        return "Moderate"
    if complexity <= 20:
        return "High"
    return "Critical"


def analyze_module_complexity(source_code: str) -> dict[str, Any]:
    """Compute Radon cyclomatic complexity blocks, Maintainability Index, and raw LOC metrics."""
    if not source_code.strip():
        return {
            "blocks": [],
            "maintainability_index": 100.0,
            "sloc": 0,
            "lloc": 0,
            "comments": 0,
        }

    try:
        blocks = cc_visit(source_code)
    except Exception:
        blocks = []

    try:
        mi_score = round(float(mi_visit(source_code, multi=True)), 2)
    except Exception:
        mi_score = 100.0

    try:
        raw_metrics = raw_analyze(source_code)
        sloc = int(raw_metrics.sloc)
        lloc = int(raw_metrics.lloc)
        comments = int(raw_metrics.comments)
    except Exception:
        sloc = len(source_code.splitlines())
        lloc = sloc
        comments = 0

    parsed_blocks = []
    for blk in blocks:
        fullname = f"{blk.classname}.{blk.name}" if getattr(blk, "classname", None) else blk.name
        parsed_blocks.append(
            {
                "name": blk.name,
                "fullname": fullname,
                "lineno": int(blk.lineno),
                "complexity": int(blk.complexity),
                "rank": cc_rank(blk.complexity),
                "risk_level": _map_risk_level(int(blk.complexity)),
            }
        )

    return {
        "blocks": parsed_blocks,
        "maintainability_index": mi_score,
        "sloc": sloc,
        "lloc": lloc,
        "comments": comments,
    }


def analyze_function_complexity(
    qualified_name: str,
    line_start: int,
    module_complexity: dict[str, Any],
    fallback_condition_count: int = 0,
) -> dict[str, Any]:
    """Match a function's Radon complexity block or compute a fallback score."""
    for blk in module_complexity.get("blocks", []):
        if blk["fullname"] == qualified_name or (
            blk["name"] == qualified_name.split(".")[-1] and abs(blk["lineno"] - line_start) <= 2
        ):
            return {
                "cyclomatic_complexity": blk["complexity"],
                "complexity_rank": blk["rank"],
                "risk_level": blk["risk_level"],
                "maintainability_index": module_complexity.get("maintainability_index", 100.0),
            }

    complexity = 1 + fallback_condition_count
    return {
        "cyclomatic_complexity": complexity,
        "complexity_rank": cc_rank(complexity),
        "risk_level": _map_risk_level(complexity),
        "maintainability_index": module_complexity.get("maintainability_index", 100.0),
    }
