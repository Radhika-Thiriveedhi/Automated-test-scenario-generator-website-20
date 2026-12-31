"""Safe file system operations for TestForge."""

from __future__ import annotations

import hashlib
import re
import shutil
from pathlib import Path


def ensure_directory(path: str | Path) -> Path:
    """Create directory and parents if missing."""
    target = Path(path)
    target.mkdir(parents=True, exist_ok=True)
    return target


def sanitize_filename(filename: str, fallback: str = "uploaded_file.py") -> str:
    """Strip unsafe path components and normalize a filename."""
    base = Path(filename or fallback).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._")
    return cleaned or fallback


def compute_sha256(content: bytes | str) -> str:
    """Return hex SHA-256 digest for source content."""
    data = content.encode("utf-8", errors="replace") if isinstance(content, str) else content
    return hashlib.sha256(data).hexdigest()


def read_text_safe(path: str | Path) -> str:
    """Read UTF-8 text file safely with BOM stripping."""
    return Path(path).read_text(encoding="utf-8-sig", errors="replace")


def write_text_safe(path: str | Path, content: str) -> Path:
    """Write UTF-8 text file creating parent folders if needed."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return target


def copy_project_tree(source_dir: str | Path, dest_dir: str | Path) -> Path:
    """Copy Python source tree cleanly while excluding cache and git artifacts."""
    src = Path(source_dir)
    dst = Path(dest_dir)
    if dst.exists():
        shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git", ".pytest_cache", "venv", ".venv"),
    )
    return dst
