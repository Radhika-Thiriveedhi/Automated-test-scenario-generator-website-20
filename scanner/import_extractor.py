"""AST-based import statement extractor."""

from __future__ import annotations

import ast


def extract_imports(tree: ast.AST) -> list[str]:
    """Extract normalized module import strings from a parsed AST."""
    imports: list[str] = []
    seen: set[str] = set()

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                if name not in seen:
                    seen.add(name)
                    imports.append(name)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            prefix = "." * node.level
            for alias in node.names:
                entry = f"{prefix}{module}.{alias.name}" if module else f"{prefix}{alias.name}"
                if entry not in seen:
                    seen.add(entry)
                    imports.append(entry)
    return imports
