"""Unit tests for analyzer.exception_analyzer."""

import ast

from analyzer.exception_analyzer import analyze_exceptions


def test_detects_explicit_raise_and_division_hazard():
    source = '''
def safe_ratio(total, count):
    if total < 0:
        raise ValueError("Total cannot be negative")
    return total / count
'''
    fn_node = ast.parse(source).body[0]
    findings = analyze_exceptions(fn_node)
    exc_types = {f["exception_type"] for f in findings}
    assert "ValueError" in exc_types
    assert "ZeroDivisionError" in exc_types
