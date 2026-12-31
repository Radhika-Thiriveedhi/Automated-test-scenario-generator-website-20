"""Unit tests for generator.positive_test_generator."""

import ast

from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function
from generator.positive_test_generator import generate_positive_tests
from scanner.function_extractor import extract_functions


def test_generates_positive_scenarios_for_check_age():
    source = '''
def check_age(age: int) -> str:
    if age < 0:
        return "Invalid age"
    elif age >= 18:
        return "Eligible"
    else:
        return "Not eligible"
'''
    tree = ast.parse(source)
    fn = extract_functions(tree, source)[0]
    analyzed = analyze_function(fn, analyze_module_complexity(source))
    scenarios = generate_positive_tests(analyzed)
    expected_vals = {s["expected_value"] for s in scenarios}
    assert "'Eligible'" in expected_vals
    assert "'Not eligible'" in expected_vals
    assert "'Invalid age'" in expected_vals
