"""AST-based function parameter and default value extractor."""

from __future__ import annotations

import ast
from typing import Any


def _safe_unparse(node: ast.AST | None) -> str:
    if node is None:
        return ""
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _infer_type_from_default(default_node: ast.AST | None) -> str:
    if default_node is None:
        return ""
    if isinstance(default_node, ast.Constant):
        val = default_node.value
        if isinstance(val, bool):
            return "bool"
        if isinstance(val, int):
            return "int"
        if isinstance(val, float):
            return "float"
        if isinstance(val, str):
            return "str"
        if val is None:
            return "optional"
    if isinstance(default_node, ast.List):
        return "list"
    if isinstance(default_node, ast.Dict):
        return "dict"
    if isinstance(default_node, ast.Tuple):
        return "tuple"
    if isinstance(default_node, ast.Set):
        return "set"
    return ""


def extract_parameters(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
    is_method: bool = False,
) -> list[dict[str, Any]]:
    """Extract ordered parameters, kinds, type annotations, and defaults from a function AST."""
    args_obj = func_node.args
    params: list[dict[str, Any]] = []

    positional_args = list(args_obj.posonlyargs) + list(args_obj.args)
    defaults = list(args_obj.defaults)
    default_offset = len(positional_args) - len(defaults)

    position = 0
    for idx, arg in enumerate(positional_args):
        kind = "posonly" if idx < len(args_obj.posonlyargs) else "positional"
        if is_method and idx == 0 and arg.arg in ("self", "cls"):
            kind = arg.arg

        default_node = defaults[idx - default_offset] if idx >= default_offset else None
        has_default = default_node is not None
        type_ann = _safe_unparse(arg.annotation)
        default_repr = _safe_unparse(default_node) if has_default else ""
        inferred = _infer_type_from_default(default_node)

        params.append(
            {
                "name": arg.arg,
                "position": position,
                "kind": kind,
                "type_annotation": type_ann,
                "inferred_type": inferred or "any",
                "has_default": has_default,
                "default_value": default_repr,
                "constraints": [],
            }
        )
        position += 1

    if args_obj.vararg:
        params.append(
            {
                "name": f"*{args_obj.vararg.arg}",
                "position": position,
                "kind": "var_positional",
                "type_annotation": _safe_unparse(args_obj.vararg.annotation),
                "inferred_type": "tuple",
                "has_default": False,
                "default_value": "",
                "constraints": [],
            }
        )
        position += 1

    for kw_arg, kw_default in zip(args_obj.kwonlyargs, args_obj.kw_defaults):
        has_default = kw_default is not None
        params.append(
            {
                "name": kw_arg.arg,
                "position": position,
                "kind": "keyword_only",
                "type_annotation": _safe_unparse(kw_arg.annotation),
                "inferred_type": _infer_type_from_default(kw_default) or "any",
                "has_default": has_default,
                "default_value": _safe_unparse(kw_default) if has_default else "",
                "constraints": [],
            }
        )
        position += 1

    if args_obj.kwarg:
        params.append(
            {
                "name": f"**{args_obj.kwarg.arg}",
                "position": position,
                "kind": "var_keyword",
                "type_annotation": _safe_unparse(args_obj.kwarg.annotation),
                "inferred_type": "dict",
                "has_default": False,
                "default_value": "",
                "constraints": [],
            }
        )

    return params
