import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from chefcore.tasks import operate


class SchedulerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_task(self, action, task=None, **kwargs):
        return operate(self.root, action, task, **kwargs)

    def add(self, key, **kwargs):
        return self.run_task("add", key, criteria="Run checks", **kwargs)

    def test_overlap_transaction(self):
        self.add("a", files=["src"])
        self.add("b", files=["SRC/b.py"])
        def claim(key):
            try:
                self.run_task("claim", key, actor=key)
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sum(pool.map(claim, ["a", "b"])), 1)

    def test_cycle_prevention_and_sequencing(self):
        with self.assertRaises(ValueError):
            self.add("a", deps=["a"])
        self.add("a")
        self.add("b", deps=["a"])
        with self.assertRaises(ValueError):
            self.add("a", deps=["b"])
        with self.assertRaises(ValueError):
            self.run_task("claim", "b", actor="line")
        self.run_task("claim", "a", actor="line")
        self.run_task("finish", "a", actor="line", reason="Checked")
        self.run_task("claim", "b", actor="line")

    def test_recovery(self):
        self.add("a", needs=["python"])
        with self.assertRaises(ValueError):
            self.run_task("claim", "a", actor="a")
        self.run_task("claim", "a", actor="a", now=1, lease=5, skills=["python"])
        with self.assertRaises(ValueError):
            self.run_task("recover", "a", now=5, reason="Stopped")
        self.run_task("recover", "a", now=7, reason="Stopped")
        self.run_task("claim", "a", actor="b", skills=["python"])
        self.assertEqual(len(self.run_task("history")), 4)

    def test_idempotence(self):
        for repeat in range(2):
            self.add("x")
            self.run_task("propose", "x", actor="line")
            self.run_task("claim", "x", actor="line")
        self.assertEqual(len(self.run_task("history")), 3)

    def test_paths(self):
        for path in ("../src", "C:foo", ".chef/db", "/tmp", "a/../../x"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.add("x", files=[path])
