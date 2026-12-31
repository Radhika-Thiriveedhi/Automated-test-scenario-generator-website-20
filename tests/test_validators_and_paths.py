"""Unit tests for utils validators, helpers, and path traversal checks."""

from __future__ import annotations

from pathlib import Path

from utils.file_handler import sanitize_filename
from utils.helpers import format_bytes, format_timestamp, priority_badge_class, risk_badge_class
from utils.path_utils import is_within_directory, relative_path_to_module
from utils.validators import parse_safe_python_literal, validate_identifier


def test_validate_identifier_and_safe_literal() -> None:
    assert validate_identifier("123 bad-name!") == "t_123_bad_name"
    ok, val, _ = parse_safe_python_literal("[1, 2, 3]")
    assert ok and val == [1, 2, 3]
    ok_str, val_str, _ = parse_safe_python_literal("__import__('os')")
    assert ok_str and isinstance(val_str, str)


def test_formatters_and_badges() -> None:
    assert format_bytes(2048) == "2.0 KB"
    assert format_timestamp("2026-12-31T10:15:00") == "2026-12-31 10:15"
    assert risk_badge_class("critical") == "tf-badge-crimson"
    assert priority_badge_class("high") == "tf-badge-rust"


def test_sanitize_filename_and_within_dir(tmp_path: Path) -> None:
    assert ".." not in sanitize_filename("../../evil.py")
    assert is_within_directory(tmp_path / "sub" / "a.py", tmp_path) is True
    assert is_within_directory(tmp_path.parent / "escape.py", tmp_path) is False
    assert relative_path_to_module("pkg/orders.py") == "pkg.orders"


def test_source_validator_checks() -> None:
    from utils.source_validator import validate_python_source

    assert validate_python_source("def add(a, b):\n    return a + b\n").valid is True
    assert validate_python_source("def broken(:").valid is False


def test_sanitize_filename_edge_cases() -> None:
    assert sanitize_filename("foo/bar\\baz.py").endswith("baz.py") or "baz" in sanitize_filename("foo/bar\\baz.py")
    assert sanitize_filename("") != ""


def test_sibling_prefix_trap_blocked(tmp_path: Path) -> None:
    base = tmp_path / "proj"
    base.mkdir()
    evil = tmp_path / "proj_evil" / "secret.py"
    assert is_within_directory(evil, base) is False
