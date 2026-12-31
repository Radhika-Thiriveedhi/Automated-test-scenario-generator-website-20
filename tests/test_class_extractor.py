"""Unit tests for scanner.class_extractor."""

import ast

from scanner.class_extractor import extract_classes


def test_extracts_class_bases_docstrings_and_methods():
    source = '''
class BaseRepo:
    pass

class UserRepo(BaseRepo):
    """Repository for users."""

    def get_user(self, user_id: int):
        return user_id

    def save_user(self, name: str):
        return name
'''
    tree = ast.parse(source)
    classes = extract_classes(tree)
    assert len(classes) == 2
    user_repo = [c for c in classes if c["name"] == "UserRepo"][0]
    assert user_repo["base_classes"] == ["BaseRepo"]
    assert user_repo["method_count"] == 2
    assert "Repository for users." in user_repo["docstring"]
