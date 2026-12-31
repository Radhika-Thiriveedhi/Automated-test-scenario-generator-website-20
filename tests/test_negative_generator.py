"""Unit tests for generator.negative_test_generator."""

import ast

from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function
from generator.negative_test_generator import generate_negative_tests
from scanner.function_extractor import extract_functions


def test_generates_negative_and_type_probe_scenarios():
    source = '''
def double_positive(age: int) -> int:
    if age < 0:
        raise ValueError("Must be >= 0")
    return age * 2
'''
    tree = ast.parse(source)
    fn = extract_functions(tree, source)[0]
    analyzed = analyze_function(fn, analyze_module_complexity(source))
    scenarios = generate_negative_tests(analyzed)
    assert any(s["expected_exception"] == "ValueError" for s in scenarios)
    assert any(s["expected_exception"] == "TypeError" for s in scenarios)
    type_probe = [s for s in scenarios if s["expected_exception"] == "TypeError"][0]
    assert type_probe["status"] == "draft"
