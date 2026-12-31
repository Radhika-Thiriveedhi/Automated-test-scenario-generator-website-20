"""Unit tests for analyzer.condition_analyzer."""

import ast

from analyzer.condition_analyzer import analyze_conditions


def test_detects_if_elif_and_comparisons():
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
    conditions = analyze_conditions(fn_node)
    assert len(conditions) == 2
    assert conditions[0]["kind"] == "if"
    assert conditions[1]["kind"] == "elif"
    assert conditions[0]["comparisons"][0]["operator"] == "<"
    assert conditions[1]["comparisons"][0]["numeric_right"] == 18
