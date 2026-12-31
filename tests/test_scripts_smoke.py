"""Verify TestForge QA scripts execute cleanly and pass gates."""

from __future__ import annotations

from scripts.check_quality import run_quality_check
from scripts.verify_platform import run_smoke


def test_quality_gate_script_passes() -> None:
    assert run_quality_check() == 0


def test_platform_smoke_script_passes() -> None:
    assert run_smoke() == 0
