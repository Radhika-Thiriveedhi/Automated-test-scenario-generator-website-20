"""Python source file discovery separating application modules from existing tests."""

from __future__ import annotations

from pathlib import Path

from scanner.directory_scanner import scan_directory


def is_test_filename(file_path: str | Path) -> bool:
    """Determine if a file follows pytest test file naming conventions."""
    name = Path(file_path).name.lower()
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py"


def discover_python_files(root_dir: str | Path) -> dict[str, list[Path]]:
    """Return discovered .py files partitioned into source_files and test_files."""
    all_files = scan_directory(root_dir)
    source_files: list[Path] = []
    test_files: list[Path] = []

    for fpath in all_files:
        if fpath.suffix.lower() != ".py":
            continue
        if is_test_filename(fpath):
            test_files.append(fpath)
        else:
            source_files.append(fpath)

    return {"source_files": source_files, "test_files": test_files}
