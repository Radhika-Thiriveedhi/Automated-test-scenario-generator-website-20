"""Formatting, JSON, and warm-palette badge helpers for TestForge templates."""

from __future__ import annotations

import json
from typing import Any


def format_bytes(size: int | float | None) -> str:
    """Format byte size into human-readable units."""
    value = float(size or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024.0 or unit == "GB":
            return f"{int(value)} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024.0
    return "0 B"


def format_timestamp(ts: str | None) -> str:
    """Format SQLite ISO timestamps cleanly for display."""
    if not ts:
        return "—"
    return str(ts).replace("T", " ")[:16]


def loads_json(raw: Any, default: Any = None) -> Any:
    """Safely deserialize JSON text or return pre-parsed collections with fallback."""
    fallback = [] if default is None else default
    if raw is None or raw == "":
        return fallback
    if isinstance(raw, (list, dict)):
        return raw
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return fallback


def category_badge_class(category: str | None) -> str:
    """Return zero-blue semantic CSS badge class for test scenario categories."""
    mapping = {
        "positive": "tf-badge-sage",
        "negative": "tf-badge-rust",
        "boundary": "tf-badge-amber",
        "exception": "tf-badge-crimson",
        "branch": "tf-badge-olive",
        "edge": "tf-badge-taupe",
        "custom": "tf-badge-plum",
    }
    return mapping.get((category or "").lower(), "tf-badge-taupe")


def status_badge_class(status: str | None) -> str:
    """Return zero-blue semantic CSS badge class for scenario or execution status."""
    mapping = {
        "approved": "tf-badge-sage",
        "passed": "tf-badge-sage",
        "analyzed": "tf-badge-sage",
        "applied": "tf-badge-sage",
        "draft": "tf-badge-amber",
        "partial": "tf-badge-amber",
        "edited": "tf-badge-olive",
        "open": "tf-badge-amber",
        "failed": "tf-badge-crimson",
        "error": "tf-badge-crimson",
        "rejected": "tf-badge-crimson",
        "dismissed": "tf-badge-taupe",
        "created": "tf-badge-taupe",
    }
    return mapping.get((status or "").lower(), "tf-badge-taupe")


def risk_badge_class(risk: str | None) -> str:
    """Return zero-blue semantic CSS badge class for function complexity risk."""
    mapping = {
        "low": "tf-badge-sage",
        "moderate": "tf-badge-amber",
        "high": "tf-badge-rust",
        "critical": "tf-badge-crimson",
    }
    return mapping.get((risk or "").lower(), "tf-badge-taupe")


def priority_badge_class(priority: str | None) -> str:
    """Return zero-blue semantic CSS badge class for priority."""
    mapping = {
        "critical": "tf-badge-crimson",
        "high": "tf-badge-rust",
        "medium": "tf-badge-amber",
        "low": "tf-badge-taupe",
    }
    return mapping.get((priority or "").lower(), "tf-badge-taupe")
