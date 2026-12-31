"""Security tests for archive extraction against ZipSlip traversal and bloat."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

from utils.zip_extractor import ZipExtractionError, validate_and_extract_zip


def test_safe_extract_zip_blocks_zipslip(tmp_path: Path) -> None:
    archive = tmp_path / "evil.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("../../outside.py", "print(1)")
    with pytest.raises(ZipExtractionError):
        validate_and_extract_zip(archive, tmp_path / "out")


def test_safe_extract_zip_extracts_valid_python_files(tmp_path: Path) -> None:
    archive = tmp_path / "good.zip"
    with zipfile.ZipFile(archive, "w") as zf:
        zf.writestr("pkg/mod.py", "def ok():\n    return 1\n")
    extracted = validate_and_extract_zip(archive, tmp_path / "out")
    assert any(p.name == "mod.py" for p in extracted)


def test_safe_extract_zip_empty(tmp_path: Path) -> None:
    archive = tmp_path / "empty.zip"
    with zipfile.ZipFile(archive, "w"):
        pass
    res = validate_and_extract_zip(archive, tmp_path / "empty_out")
    assert res == []
