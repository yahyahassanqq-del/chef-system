import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chefcore.gate import Gate


class ConcurrentAcceptanceTests(unittest.TestCase):
    def test_new_veto_during_decision_cannot_approve(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "check.py").write_text("print('ok')", encoding="utf-8")
            gate = Gate(root)
            gate.plan("race", ["check.py"], {"check": [sys.executable, "-B", "check.py"]})
            gate.test("race", "check", authorized=True)
            other = Gate(root)
            append = gate._append

            def write_veto_before_decision(task, kind, data, **kwargs):
                if kind == "decision":
                    other.finding(task, "race-veto", "critical", "Independent verifier found a blocker")
                return append(task, kind, data, **kwargs)

            with patch.object(gate, "_append", side_effect=write_veto_before_decision):
                self.assertEqual(gate.verify("race")["verdict"], "WITHHELD")
            self.assertEqual(gate.verify("race")["verdict"], "BLOCKED")
            self.assertFalse(any(e["data"].get("verdict") == "APPROVED" for e in gate.history("race")))
