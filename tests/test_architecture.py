import ast
import unittest
from pathlib import Path
class ArchitectureTest(unittest.TestCase):
    def test_inward_dependencies(self):
        root=Path(__file__).parents[1]/"src/employee_management"
        for layer in ("domain","application"):
            for path in (root/layer).rglob("*.py"):
                for node in ast.walk(ast.parse(path.read_text())):
                    names=[x.name for x in node.names] if isinstance(node,ast.Import) else [node.module or ""] if isinstance(node,ast.ImportFrom) else []
                    for name in names:
                        self.assertFalse(any(x in name.split(".") for x in ("fastapi","pydantic","sqlalchemy","sqlmodel","tortoise","peewee","piccolo","asyncpg","infrastructure","presentation")),str(path))
                        if layer=="domain": self.assertNotIn("application",name.split("."))
