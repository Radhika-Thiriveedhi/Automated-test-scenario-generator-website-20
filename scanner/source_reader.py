"""Safe Python source file reading and snippet slicing utilities."""

from __future__ import annotations

from pathlib import Path

from utils.file_handler import compute_sha256, read_text_safe


def read_source_file(file_path: str | Path) -> dict[str, object]:
    """Read a Python file and return content, line count, byte size, and SHA-256 hash."""
    path = Path(file_path)
    content = read_text_safe(path)
    lines = content.splitlines()
    return {
        "path": path,
        "content": content,
        "lines": lines,
        "line_count": len(lines),
        "size_bytes": path.stat().st_size if path.exists() else len(content.encode("utf-8")),
        "sha256_hash": compute_sha256(content),
    }


def slice_source_lines(source_code: str, line_start: int, line_end: int) -> str:
    """Extract 1-indexed inclusive source lines for a function or class snippet."""
    lines = source_code.splitlines()
    start_idx = max(0, line_start - 1)
    end_idx = min(len(lines), max(start_idx + 1, line_end))
    return "\n".join(lines[start_idx:end_idx])
