"""Path containment and Python import path utilities."""

from __future__ import annotations

from pathlib import Path


def is_within_directory(target: str | Path, base_dir: str | Path) -> bool:
    """Return True if target resolves inside base_dir."""
    resolved_target = Path(target).resolve()
    resolved_base = Path(base_dir).resolve()
    try:
        resolved_target.relative_to(resolved_base)
        return True
    except ValueError:
        return False


def to_posix_relative(file_path: str | Path, root_dir: str | Path) -> str:
    """Compute normalized forward-slash relative path."""
    rel = Path(file_path).resolve().relative_to(Path(root_dir).resolve())
    return rel.as_posix()


def relative_path_to_module(relative_path: str) -> str:
    """Convert a relative .py path like 'pkg/orders.py' into importable module 'pkg.orders'."""
    posix = relative_path.replace("\\", "/").strip("/")
    if posix.endswith(".py"):
        posix = posix[:-3]
    parts = [p for p in posix.split("/") if p and p != "__init__"]
    return ".".join(parts) if parts else "module"
