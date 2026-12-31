"""Unit tests for directory scanner, import extractor, and scan engine."""

from __future__ import annotations

import ast
from pathlib import Path

from scanner.import_extractor import extract_imports
from scanner.scan_engine import ScanEngine


def test_extract_imports_handles_standard_and_from_imports() -> None:
    tree = ast.parse("import math\nfrom datetime import date\n")
    imports = extract_imports(tree)
    assert len(imports) == 2


def test_scan_engine_ignores_pycache(tmp_path: Path) -> None:
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "junk.py").write_text("x = 1", encoding="utf-8")
    (tmp_path / "logic.py").write_text("def double(n: int) -> int:\n    return n * 2\n", encoding="utf-8")
    res = ScanEngine().scan(tmp_path)
    assert len(res["files"]) == 1
    assert len(res["files"][0]["functions"]) == 1


def test_scan_engine_handles_syntax_error(tmp_path: Path) -> None:
    (tmp_path / "broken.py").write_text("def oops(:\n", encoding="utf-8")
    res = ScanEngine().scan(tmp_path)
    assert res["files"][0]["syntax_valid"] is False
