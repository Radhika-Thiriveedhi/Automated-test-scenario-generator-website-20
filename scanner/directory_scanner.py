"""Directory traversal helper excluding virtual environments and build caches."""

from __future__ import annotations

import os
from pathlib import Path

from utils.constants import EXCLUDED_DIRS


def scan_directory(root_dir: str | Path) -> list[Path]:
    """Recursively list all regular files under root_dir, skipping cache/env directories."""
    root = Path(root_dir)
    if not root.exists():
        return []
    if root.is_file():
        return [root]

    discovered: list[Path] = []
    for current_root, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS and not d.startswith("."))
        for fname in sorted(filenames):
            discovered.append(Path(current_root) / fname)
    return discovered
