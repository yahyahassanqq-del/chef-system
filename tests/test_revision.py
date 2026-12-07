import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from chefcore.gate import Gate
from chefcore.revision import capture


@unittest.skipUnless(shutil.which("git"), "Git unavailable")
class RevisionTests(unittest.TestCase):
    def test_committed_and_dirty_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            def git(*args):
                subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)
            git("init")
            path = root / "amount.txt"
            path.write_bytes(b"42")
            git("add", "amount.txt")
            git("-c", "user.email=local@example.invalid", "-c", "user.name=fixture",
                "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            Gate(root).plan("check", ["amount.txt"], {})
            args = SimpleNamespace(root=root, task="check")
            self.assertFalse(capture(args)["data"]["files"]["amount.txt"]["working_bytes_differ_from_commit"])
            path.write_bytes(b"43")
            self.assertTrue(capture(args)["data"]["files"]["amount.txt"]["working_bytes_differ_from_commit"])
