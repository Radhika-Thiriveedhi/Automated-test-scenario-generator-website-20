"""Single-function static AST analysis aggregator."""

from __future__ import annotations

import ast
from typing import Any

from analyzer.boundary_analyzer import analyze_boundaries
from analyzer.branch_analyzer import analyze_branches
from analyzer.complexity_analyzer import analyze_function_complexity
from analyzer.condition_analyzer import analyze_conditions
from analyzer.exception_analyzer import analyze_exceptions
from analyzer.input_type_analyzer import analyze_input_types
from analyzer.loop_analyzer import analyze_loops
from analyzer.parameter_analyzer import analyze_parameters
from analyzer.return_type_analyzer import analyze_returns


def analyze_function(
    func_record: dict[str, Any],
    module_complexity: dict[str, Any],
) -> dict[str, Any]:
    """Run all AST analyzers on a single extracted function/method record."""
    func_node: ast.FunctionDef | ast.AsyncFunctionDef = func_record["ast_node"]
    enriched_params = analyze_parameters(func_node, func_record.get("parameters", []))
    conditions = analyze_conditions(func_node)
    branches = analyze_branches(func_node)
    loops = analyze_loops(func_node)
    exceptions = analyze_exceptions(func_node)
    returns_info = analyze_returns(func_node, func_record.get("return_annotation", ""))
    boundaries = analyze_boundaries(func_node, enriched_params)
    input_specs = analyze_input_types(enriched_params)
    complexity = analyze_function_complexity(
        func_record["qualified_name"],
        func_record["line_start"],
        module_complexity,
        fallback_condition_count=len(conditions),
    )

    return {
        **func_record,
        "parameters": enriched_params,
        "conditions": conditions,
        "branches": branches,
        "loops": loops,
        "exceptions": exceptions,
        "boundaries": boundaries,
        "returns": returns_info["returns"],
        "inferred_return_type": returns_info["inferred_return_type"],
        "input_specs": input_specs,
        "condition_count": len(conditions),
        "branch_count": max(1, len(branches)),
        "loop_count": len(loops),
        "exception_count": len(exceptions),
        **complexity,
    }
