"""Unit tests for generator.pytest_generator."""

import ast

from analyzer.complexity_analyzer import analyze_module_complexity
from analyzer.function_analyzer import analyze_function
from generator.test_generation_engine import TestGenerationEngine
from scanner.function_extractor import extract_functions


def test_renders_valid_pytest_module():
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
    analyzed["id"] = 1
    analyzed["relative_path"] = "eligibility.py"

    engine = TestGenerationEngine()
    res = engine.generate_for_project("Eligibility", [analyzed])
    code = res["pytest_code"]
    assert "import pytest" in code
    assert "from eligibility import check_age" in code
    assert "def test_check_age_" in code
    ast.parse(code)
