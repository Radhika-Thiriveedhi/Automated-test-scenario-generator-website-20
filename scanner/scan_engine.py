"""High-level coordinator for scanning Python projects into AST structural records."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from scanner.class_extractor import extract_classes
from scanner.function_extractor import extract_functions
from scanner.project_scanner import scan_project_directory


class ScanEngine:
    """Coordinates file discovery, syntax validation, and class/function/parameter extraction."""

    def scan(self, root_dir: str | Path) -> dict[str, Any]:
        """Scan a project directory or single Python file into a structured scan bundle."""
        scanned_files = scan_project_directory(root_dir)
        file_records: list[dict[str, Any]] = []
        existing_test_functions: set[str] = set()

        total_classes = 0
        total_functions = 0

        for fmeta in scanned_files:
            tree = fmeta["ast_tree"]
            if fmeta["is_test_file"]:
                if tree is not None:
                    for fn in extract_functions(tree, fmeta["content"]):
                        existing_test_functions.add(fn["name"])
                file_records.append(
                    {
                        **fmeta,
                        "classes": [],
                        "functions": [],
                    }
                )
                continue

            classes = extract_classes(tree) if tree is not None else []
            functions = extract_functions(tree, fmeta["content"]) if tree is not None else []
            total_classes += len(classes)
            total_functions += len(functions)

            file_records.append(
                {
                    **fmeta,
                    "classes": classes,
                    "functions": functions,
                }
            )

        return {
            "files": file_records,
            "existing_test_functions": sorted(existing_test_functions),
            "summary": {
                "total_files": len(file_records),
                "source_files": sum(1 for f in file_records if not f["is_test_file"]),
                "test_files": sum(1 for f in file_records if f["is_test_file"]),
                "total_classes": total_classes,
                "total_functions": total_functions,
                "syntax_errors": sum(1 for f in file_records if not f["syntax_valid"]),
            },
        }
