"""Verify TestForge QA scripts execute cleanly and pass gates."""

from __future__ import annotations

from scripts.check_quality import run_quality_check
from scripts.verify_platform import run_smoke


def test_quality_gate_script_passes() -> None:
    assert run_quality_check() == 0


def test_platform_smoke_script_passes() -> None:
    assert run_smoke() == 0


def test_scan_dups_detects_duplicate_files(tmp_path) -> None:
    from scripts.check_quality import _scan_dups

    a = tmp_path / "a.py"
    b = tmp_path / "b.py"
    body = "\n".join(f"very_long_statement_number_{i} = {i} + 100" for i in range(8))
    a.write_text(body, encoding="utf-8")
    b.write_text(body, encoding="utf-8")
    assert _scan_dups([a, b], win=6, min_chars=120, strip_comments=True) >= 1


def test_scan_dups_unique_files(tmp_path) -> None:
    from scripts.check_quality import _scan_dups

    a = tmp_path / "u1.py"
    b = tmp_path / "u2.py"
    a.write_text("alpha = 1\n", encoding="utf-8")
    b.write_text("beta = 2\n", encoding="utf-8")
    assert _scan_dups([a, b], win=6, min_chars=120, strip_comments=True) == 0


def test_core_docs_exist() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parent.parent / "docs"
    for name in ("ARCHITECTURE.md", "SECURITY.md", "API_REFERENCE.md", "CONTRIBUTORS.md"):
        assert (root / name).is_file() and (root / name).stat().st_size > 50
