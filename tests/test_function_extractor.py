"""Unit tests for scanner.function_extractor."""

import ast

from scanner.function_extractor import extract_functions


def test_extracts_top_level_and_method_functions():
    source = '''
class Service:
    def run(self, x: int) -> int:
        return x + 1

async def fetch_data(limit: int = 10):
    return limit
'''
    tree = ast.parse(source)
    funcs = extract_functions(tree, source)
    qnames = [f["qualified_name"] for f in funcs]
    assert "Service.run" in qnames
    assert "fetch_data" in qnames
    async_fn = [f for f in funcs if f["name"] == "fetch_data"][0]
    assert async_fn["is_async"] is True
    assert async_fn["is_method"] is False
