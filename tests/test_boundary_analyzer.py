"""Unit tests for analyzer.boundary_analyzer."""

import ast

from analyzer.boundary_analyzer import analyze_boundaries
from analyzer.parameter_analyzer import analyze_parameters
from scanner.parameter_extractor import extract_parameters


def test_extracts_numeric_and_divisor_boundaries():
    source = '''
def check_score(score, divisor):
    if score >= 75:
        return score / divisor
    return 0
'''
    fn_node = ast.parse(source).body[0]
    params = analyze_parameters(fn_node, extract_parameters(fn_node))
    boundaries = analyze_boundaries(fn_node, params)
    score_b = [b for b in boundaries if b["parameter"] == "score"][0]
    div_b = [b for b in boundaries if b["parameter"] == "divisor"][0]
    assert 74 in score_b["test_values"]
    assert 75 in score_b["test_values"]
    assert 76 in score_b["test_values"]
    assert 0 in div_b["test_values"]
