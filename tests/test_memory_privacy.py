import ast
import re
import unittest
from pathlib import Path


def load_memory_filter():
    source = (Path(__file__).resolve().parents[1] / "main.py").read_text(
        encoding="utf-8"
    )
    tree = ast.parse(source)
    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "is_sensitive_memory_candidate"
    )
    isolated_module = ast.Module(body=[function], type_ignores=[])
    namespace = {"re": re}
    exec(compile(isolated_module, "main.py", "exec"), namespace)
    return namespace["is_sensitive_memory_candidate"]


is_sensitive_memory_candidate = load_memory_filter()


class MemoryPrivacyFilterTests(unittest.TestCase):
    def test_blocks_sensitive_categories(self):
        cases = [
            ("age", "14"),
            ("name", "a first name"),
            ("health", "medical details"),
            ("contact", "person@example.com"),
            ("project", "My name is Alex"),
            ("project", "I am 14 years old"),
            ("project", "123456789"),
            ("credential", "my password"),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.assertTrue(is_sensitive_memory_candidate(key, value))

    def test_allows_general_project_and_preference_memories(self):
        cases = [
            ("favourite_game", "Elden Ring"),
            ("project", "MERROW is a dark fantasy RPG"),
            ("preference", "I prefer concise explanations"),
            ("software_package", "Python package"),
            ("project", "rename_tool"),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                self.assertFalse(is_sensitive_memory_candidate(key, value))


if __name__ == "__main__":
    unittest.main()
