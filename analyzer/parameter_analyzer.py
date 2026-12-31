"""Static parameter domain and constraint inference from AST usage and annotations."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.ast_analyzer import extract_numeric_literal, safe_unparse
from utils.constants import (
    BOOL_PARAM_HINTS,
    COLLECTION_PARAM_HINTS,
    NUMERIC_PARAM_HINTS,
    STRING_PARAM_HINTS,
)


def _normalize_annotation(annotation: str) -> str:
    ann = (annotation or "").strip().lower()
    if not ann:
        return ""
    if "bool" in ann:
        return "bool"
    if "int" in ann:
        return "int"
    if "float" in ann:
        return "float"
    if "str" in ann:
        return "str"
    if "list" in ann or "sequence" in ann:
        return "list"
    if "dict" in ann or "mapping" in ann:
        return "dict"
    if "set" in ann:
        return "set"
    if "tuple" in ann:
        return "tuple"
    return ""


def _infer_from_body(func_node: ast.AST, param_name: str) -> tuple[str, list[str]]:
    inferred = ""
    constraints: list[str] = []

    for node in ast.walk(func_node):
        if isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and node.left.id == param_name:
            for op, comp in zip(node.ops, node.comparators):
                num = extract_numeric_literal(comp)
                if num is not None:
                    inferred = inferred or ("float" if isinstance(num, float) else "int")
                    constraints.append(f"{param_name} {safe_unparse(node)}")
                elif isinstance(comp, ast.Constant) and isinstance(comp.value, str):
                    inferred = inferred or "str"
                    constraints.append(f"compares against '{comp.value}'")
                elif isinstance(op, (ast.In, ast.NotIn)):
                    constraints.append(f"membership test {safe_unparse(node)}")
        elif isinstance(node, ast.Call):
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == param_name
            ):
                if node.func.attr in ("strip", "lower", "upper", "split", "partition", "startswith", "endswith"):
                    inferred = "str"
                    constraints.append(f"string method .{node.func.attr}()")
                elif node.func.attr in ("append", "extend", "pop", "sort"):
                    inferred = "list"
                    constraints.append(f"list method .{node.func.attr}()")
                elif node.func.attr in ("keys", "values", "items", "get"):
                    inferred = "dict"
                    constraints.append(f"dict method .{node.func.attr}()")
            elif (
                isinstance(node.func, ast.Name)
                and node.func.id == "len"
                and node.args
                and isinstance(node.args[0], ast.Name)
                and node.args[0].id == param_name
            ):
                inferred = inferred or "list"
                constraints.append("sized via len()")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.FloorDiv, ast.Mod)):
            if isinstance(node.right, ast.Name) and node.right.id == param_name:
                inferred = inferred or "float"
                constraints.append("non-zero divisor")
        elif isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == param_name:
            inferred = inferred or "list"
            constraints.append("indexed via []")

    return inferred, list(dict.fromkeys(constraints))


def analyze_parameters(
    func_node: ast.FunctionDef | ast.AsyncFunctionDef,
    extracted_params: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Enrich extracted parameters with inferred types and AST usage constraints."""
    enriched: list[dict[str, Any]] = []
    for param in extracted_params:
        pname = param["name"].lstrip("*")
        kind = param.get("kind", "positional")
        if kind in ("self", "cls"):
            enriched.append({**param, "inferred_type": kind, "constraints": ["instance/class binding"]})
            continue

        ann_type = _normalize_annotation(param.get("type_annotation", ""))
        existing_inferred = param.get("inferred_type", "any")
        body_type, body_constraints = _infer_from_body(func_node, pname)

        lower_name = pname.lower()
        name_type = ""
        if lower_name in BOOL_PARAM_HINTS or lower_name.startswith(("is_", "has_", "allow_", "enable_")):
            name_type = "bool"
        elif lower_name in NUMERIC_PARAM_HINTS:
            name_type = "float" if any(k in lower_name for k in ("price", "amount", "rate", "pct", "score", "gpa")) else "int"
        elif lower_name in STRING_PARAM_HINTS:
            name_type = "str"
        elif lower_name in COLLECTION_PARAM_HINTS:
            name_type = "list"

        resolved_type = ann_type or (existing_inferred if existing_inferred not in ("any", "optional") else "") or body_type or name_type or "any"
        if param.get("has_default") and param.get("default_value") == "None" and resolved_type != "any":
            body_constraints.append("optional (defaults to None)")

        enriched.append(
            {
                **param,
                "inferred_type": resolved_type,
                "constraints": list(dict.fromkeys(list(param.get("constraints", [])) + body_constraints)),
            }
        )
    return enriched
