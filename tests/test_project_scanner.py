"""Unit tests for scanner.project_scanner and ScanEngine."""

from pathlib import Path

from scanner.project_scanner import scan_project_directory
from scanner.scan_engine import ScanEngine


def test_scan_calculator_sample_project():
    sample_dir = Path(__file__).resolve().parent.parent / "sample_projects" / "calculator"
    scanned = scan_project_directory(sample_dir)
    rel_paths = {f["relative_path"] for f in scanned}
    assert "calculator.py" in rel_paths
    assert "operations.py" in rel_paths
    assert all(f["syntax_valid"] for f in scanned)


def test_scan_engine_handles_syntax_errors(tmp_path: Path):
    bad_file = tmp_path / "broken.py"
    bad_file.write_text("def broken(:\n    pass\n", encoding="utf-8")
    engine = ScanEngine()
    result = engine.scan(tmp_path)
    assert result["summary"]["syntax_errors"] == 1
    assert result["files"][0]["syntax_valid"] is False
