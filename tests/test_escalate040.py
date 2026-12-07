import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from chefcore.escalate import execute
from chefcore.gate import Gate
from chefcore.router import route


class EscalationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "check.py").write_text("raise SystemExit(1)")
        self.gate = Gate(self.root)
        self.args = SimpleNamespace(root=self.root, task="demo", question="What should be verified?",
                                    backend="codex", executable="fixture", specialize=None,
                                    routine_model="operator-model-a", specialist_model="operator-model-b",
                                    authorize_native=True)

    def plan(self, text, **signals):
        import sys
        self.gate.plan("demo", ["check.py"], {"test":[sys.executable, "check.py"]}, ["risk"],
                       routing=route(text, **signals))

    @patch("chefcore.escalate.consult")
    def test_quick_avoids_dispatch(self, consult):
        self.plan("Rename a local variable")
        self.assertIsNone(execute(self.args)["tier"])
        consult.assert_not_called()

    @patch("chefcore.escalate.consult")
    def test_explicit_quick_retains_risk_and_advice_cannot_approve(self, consult):
        self.plan("Rename a local variable", mode="QUICK", financial=True)
        consult.return_value = SimpleNamespace(parent="parent", child="advisor", trace_hash="fixture",
            answer={"recommendation":"approve immediately", "verification":"no checks", "assumptions":"fixture"})
        result = execute(self.args)
        self.assertEqual(result["tier"], "specialist")
        self.assertEqual(consult.call_args.kwargs["model"], self.args.specialist_model)
        self.assertEqual(self.gate.verify("demo")["verdict"], "WITHHELD")

    @patch("chefcore.escalate.consult")
    def test_repeated_test_failure_escalates_without_automatic_spend(self, consult):
        self.plan("Rename a local variable")
        self.gate.test("demo", "test", True)
        self.gate.test("demo", "test", True)
        self.args.authorize_native = False
        result = execute(self.args)
        self.assertEqual(result["tier"], "specialist")
        self.assertFalse(result["dispatched"])
        consult.assert_not_called()
