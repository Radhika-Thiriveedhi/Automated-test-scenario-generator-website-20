"""Unit tests for generator.boundary_test_generator."""

import ast

from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function
from generator.boundary_test_generator import generate_boundary_tests
from scanner.function_extractor import extract_functions


def test_generates_boundary_tests_around_threshold():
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
    scenarios = generate_boundary_tests(analyzed)
    tested_inputs = {s["input_display"] for s in scenarios}
    assert "-1" in tested_inputs
    assert "0" in tested_inputs
    assert "17" in tested_inputs
    assert "18" in tested_inputs
