"""Project-wide Python source file scanner."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

from scanner.import_extractor import extract_imports
from scanner.python_file_scanner import discover_python_files
from scanner.source_reader import read_source_file
from utils.path_utils import to_posix_relative
from utils.source_validator import validate_python_source


def scan_project_directory(root_dir: str | Path) -> list[dict[str, Any]]:
    """Scan all Python files under root_dir and return validated metadata + ASTs."""
    root = Path(root_dir).resolve()
    if root.is_file():
        files_map = {"source_files": [root], "test_files": []}
        root_base = root.parent
    else:
        files_map = discover_python_files(root)
        root_base = root

    scanned: list[dict[str, Any]] = []

    for is_test, paths in ((False, files_map["source_files"]), (True, files_map["test_files"])):
        for fpath in paths:
            file_info = read_source_file(fpath)
            content = str(file_info["content"])
            rel_path = to_posix_relative(fpath, root_base)
            validation = validate_python_source(content, filename=rel_path)

            ast_tree = None
            imports: list[str] = []
            if validation.valid:
                try:
                    ast_tree = ast.parse(content, filename=rel_path)
                    imports = extract_imports(ast_tree)
                except SyntaxError:
                    pass

            scanned.append(
                {
                    "path": fpath,
                    "relative_path": rel_path,
                    "file_name": fpath.name,
                    "size_bytes": file_info["size_bytes"],
                    "line_count": file_info["line_count"],
                    "sha256_hash": file_info["sha256_hash"],
                    "content": content,
                    "imports": imports,
                    "syntax_valid": validation.valid,
                    "syntax_error": validation.error_message,
                    "is_test_file": is_test,
                    "ast_tree": ast_tree,
                }
            )

    return scanned
