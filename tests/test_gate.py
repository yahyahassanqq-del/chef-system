import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

from chefcore.gate import Gate, project_file


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.file = self.root / "calc.py"
        self.file.write_text("assert 2 + 2 == 4")
        self.gate = Gate(self.root)
        self.commands = {"arithmetic":[sys.executable,"-I","calc.py"]}

    def plan(self, **options):
        return self.gate.plan("task",["calc.py"],self.commands,**options)

    def verdict(self):
        return self.gate.verify("task")["verdict"]

    def run_test(self):
        return self.gate.test("task","arithmetic",authorized=True)

    def test_fake_receipt(self):
        self.plan()
        self.gate.record("task","test",{"exit":0,"name":"arithmetic"})
        self.assertEqual(self.verdict(),"WITHHELD")

    def test_revision_binding_and_history(self):
        self.plan()
        self.assertEqual(self.run_test()["exit"],0)
        self.assertEqual(self.verdict(),"APPROVED")
        self.file.write_text("assert False")
        self.assertEqual(self.verdict(),"WITHHELD")
        self.assertNotEqual(self.run_test()["exit"],0)
        self.assertEqual(self.verdict(),"NOT_APPROVED")
        self.assertEqual(sum(e["kind"]=="test" for e in Gate(self.root).history("task")),2)

    def test_unattested_and_self_review(self):
        self.plan(reviewers=["risk"])
        self.run_test()
        self.assertEqual(self.verdict(),"WITHHELD")
        self.gate.review("task","risk","bob","approve",{"trusted":True})
        self.assertEqual(self.verdict(),"WITHHELD")
        self.gate.attest = lambda data,proof: True  # simulated trusted host callback
        self.gate.review("task","risk","coordinator","approve")
        self.assertEqual(self.verdict(),"WITHHELD")
        self.gate.review("task","risk","bob","reject")
        self.gate.review("task","risk","carol","approve")
        self.assertEqual(self.verdict(),"NOT_APPROVED")

    def test_changed_scope_invalidates_reviews(self):
        self.plan(reviewers=["quality"])
        self.run_test()
        self.gate.attest = lambda data,proof: proof=="fixture"
        self.gate.review("task","quality","reviewer","approve","fixture")
        self.assertEqual(self.verdict(),"APPROVED")
        self.file.write_text("assert True")
        self.run_test()
        self.assertEqual(self.verdict(),"WITHHELD")

    def test_finding_blocks_through_change(self):
        self.plan()
        self.gate.finding("task","F1","financial","wrong rounding")
        self.file.write_text("assert True")
        self.assertEqual(self.verdict(),"BLOCKED")

    def test_authorization(self):
        self.plan(human=True)
        with self.assertRaises(PermissionError):
            self.gate.test("task","arithmetic")
        self.run_test()
        self.assertEqual(self.verdict(),"WITHHELD")
        self.gate.authorize("task",True)
        self.assertEqual(self.verdict(),"APPROVED")

    def test_plan_replay_and_conflicts(self):
        self.plan()
        self.plan()
        self.assertEqual(len(self.gate.history("task")),1)
        with self.assertRaises(ValueError):
            self.plan(human=True)

    def test_reject_paths(self):
        for name in ["../calc.py","C:/bad","/tmp/bad","calc.py:stream",".env",".git/config","a//b","CON"]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                project_file(self.root,name)

    def test_history_mutations(self):
        self.plan()
        conn = sqlite3.connect(self.gate.db)
        try:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("DELETE FROM events")
            conn.execute("DROP TRIGGER immutable_update")
            conn.execute("UPDATE events SET body='{}'")
            conn.commit()
        finally:
            conn.close()
        self.assertEqual(self.verdict(),"WITHHELD")

    def test_test_cannot_change_scoped_files(self):
        self.file.write_text("from pathlib import Path\nPath('calc.py').write_text('pass')")
        self.plan()
        self.assertFalse(self.run_test()["stable"])
        self.assertEqual(self.verdict(),"WITHHELD")
