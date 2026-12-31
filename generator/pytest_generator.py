"""Pytest source file generator from reviewed/approved TestForge scenarios."""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Any

from utils.path_utils import relative_path_to_module


def _build_class_init_line(
    cls_name: str,
    init_params: list[dict[str, Any]],
) -> str:
    """Construct a safe constructor instantiation statement for class methods."""
    required_args: list[str] = []
    for p in init_params:
        if p.get("kind") in ("self", "cls", "var_positional", "var_keyword"):
            continue
        if p.get("has_default"):
            continue
        ptype = p.get("inferred_type", "any")
        if ptype == "int":
            required_args.append("10")
        elif ptype == "float":
            required_args.append("10.0")
        elif ptype == "bool":
            required_args.append("True")
        elif ptype == "list":
            required_args.append("[1, 2]")
        else:
            required_args.append("'sample'")
    return f"target_instance = {cls_name}({', '.join(required_args)})"


def render_pytest_module(
    project_name: str,
    functions_by_id: dict[int, dict[str, Any]],
    scenarios: list[dict[str, Any]],
    init_params_by_class: dict[str, list[dict[str, Any]]] | None = None,
    only_approved: bool = False,
) -> str:
    """Render a runnable, PEP-8 formatted Pytest module from scenario records."""
    init_map = init_params_by_class or {}
    selected = [
        sc for sc in scenarios
        if not sc.get("is_duplicate") and (not only_approved or sc.get("status") in ("approved", "edited"))
    ]

    imports_by_module: dict[str, set[str]] = defaultdict(set)
    for sc in selected:
        fn = functions_by_id.get(sc["function_id"])
        if not fn:
            continue
        mod = relative_path_to_module(fn.get("relative_path", "module.py"))
        symbol = fn["class_name"] if fn.get("is_method") and fn.get("class_name") else fn["name"]
        imports_by_module[mod].add(symbol)

    lines: list[str] = [
        f'"""Auto-generated Pytest suite for {project_name} (TestForge)."""',
        "",
        "import pytest",
        "",
    ]

    for mod, symbols in sorted(imports_by_module.items()):
        lines.append(f"from {mod} import {', '.join(sorted(symbols))}")
    lines.append("")
    lines.append("")

    used_test_names: dict[str, int] = {}

    for sc in selected:
        fn = functions_by_id.get(sc["function_id"])
        if not fn:
            continue

        raw_name = sc["test_function_name"]
        count = used_test_names.get(raw_name, 0) + 1
        used_test_names[raw_name] = count
        test_fn_name = raw_name if count == 1 else f"{raw_name}_{count}"

        lines.append(f"def {test_fn_name}():")
        lines.append(f'    """[{sc["category"].upper()}] {sc["title"]}"""')

        if fn.get("is_method") and fn.get("class_name"):
            decs = fn.get("decorators", [])
            if isinstance(decs, str):
                try:
                    decs = json.loads(decs)
                except Exception:
                    decs = []
            if "staticmethod" not in decs and "classmethod" not in decs:
                cls_key = f"{fn.get('relative_path', '')}::{fn['class_name']}"
                lines.append(f"    {_build_class_init_line(fn['class_name'], init_map.get(cls_key, []))}")

        assertion_lines = (sc.get("assertion_code") or "assert True").splitlines()
        for al in assertion_lines:
            lines.append(f"    {al.rstrip()}" if al.startswith("    ") else f"    {al}")

        lines.append("")
        lines.append("")

    if not selected:
        lines.append("def test_placeholder_suite():")
        lines.append('    """No approved scenarios selected yet."""')
        lines.append("    assert True")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
