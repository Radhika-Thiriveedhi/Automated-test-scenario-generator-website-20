"""Unit tests for scanner.parameter_extractor."""

import ast

from scanner.parameter_extractor import extract_parameters


def test_extracts_positional_defaults_and_kwonly_parameters():
    source = '''
def compute(a: int, b: float = 2.5, *args, strict: bool = True, **kwargs):
    return a + b
'''
    fn_node = ast.parse(source).body[0]
    params = extract_parameters(fn_node, is_method=False)
    names = [p["name"] for p in params]
    assert names == ["a", "b", "*args", "strict", "**kwargs"]
    assert params[1]["has_default"] is True
    assert params[1]["default_value"] == "2.5"
    assert params[3]["kind"] == "keyword_only"
    assert params[3]["inferred_type"] == "bool"
