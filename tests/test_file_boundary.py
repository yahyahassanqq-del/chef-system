import os
import tempfile
import unittest
from pathlib import Path

from chefcore.gate import project_file


class FileBoundary(unittest.TestCase):
    def test_external_hard_link_is_not_project_context(self):
        with tempfile.TemporaryDirectory() as temp:
            parent = Path(temp)
            project = parent / "project"
            project.mkdir()
            secret = parent / "private.txt"
            secret.write_text("synthetic fixture", encoding="utf-8")
            try:
                os.link(secret, project / "context.txt")
            except OSError as exc:
                self.skipTest(str(exc))
            with self.assertRaises(ValueError):
                project_file(project, "context.txt")
