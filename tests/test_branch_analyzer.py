"""Unit tests for analyzer.branch_analyzer."""

import ast

from analyzer.branch_analyzer import analyze_branches


def test_extracts_all_if_elif_else_branches():
    source = '''
def check_age(age):
    if age < 0:
        return "Invalid age"
    elif age >= 18:
        return "Eligible"
    else:
        return "Not eligible"
'''
    fn_node = ast.parse(source).body[0]
    branches = analyze_branches(fn_node)
    assert len(branches) == 3
    kinds = [b["kind"] for b in branches]
    assert kinds == ["if", "elif", "else"]
    assert branches[1]["outcome_expr"] == "'Eligible'"
