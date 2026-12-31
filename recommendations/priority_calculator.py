"""Risk-weighted priority scorer for missing test recommendations."""

from __future__ import annotations


def calculate_priority(
    cyclomatic_complexity: int,
    gap_kind: str,
    exception_count: int = 0,
) -> tuple[int, str]:
    """Compute numeric priority score (0-100) and label ('critical', 'high', 'medium', 'low')."""
    base = 40
    if gap_kind == "missing_test":
        base = 65
    elif gap_kind == "untested_branch":
        base = 60
    elif gap_kind == "exception_gap":
        base = 62
    elif gap_kind == "boundary_gap":
        base = 52
    elif gap_kind == "weak_assertion":
        base = 45

    score = min(99, base + (min(cyclomatic_complexity, 15) * 2) + (min(exception_count, 5) * 3))
    if score >= 85:
        return score, "critical"
    if score >= 70:
        return score, "high"
    if score >= 50:
        return score, "medium"
    return score, "low"
