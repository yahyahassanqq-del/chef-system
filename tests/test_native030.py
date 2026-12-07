import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from chefcore.gate import Gate
from chefcore.native import NativeResult, codex_child, consult, review


def item(tool, receiver, states=None):
    return {"type": "item.completed", "item": {"type": "collab_tool_call", "status": "completed",
            "tool": tool, "sender_thread_id": "parent", "receiver_thread_ids": [receiver],
            "agents_states": states or {}}}


class CodexEvents(unittest.TestCase):
    def setUp(self):
        self.start = {"type": "thread.started", "thread_id": "parent"}
        self.finish = {"type": "turn.completed"}
        self.spawn = item("spawn_agent", "child")
        self.wait = item("wait", "child", {"child": {"status": "completed", "message": "child result"}})

    def test_extracts_only_native_child(self):
        self.assertEqual(codex_child([self.start, self.spawn, self.wait, self.finish]),
                         ("parent", "child", "child result"))

    def test_parent_narration_and_unrelated_wait_cannot_substitute(self):
        for trace in ([{"type": "item.completed", "item": {"type": "agent_message", "text": "I spawned"}}],
                      [self.wait, self.spawn],
                      [self.spawn, item("wait", "other", {"other": {"status": "completed", "message": "x"}})],
                      [self.spawn, self.spawn, self.wait],
                      [self.spawn, self.wait, {"type": "turn.failed"}]):
            with self.subTest(trace=trace), self.assertRaises(ValueError):
                codex_child([self.start, *trace, self.finish])

    def test_no_command_launched_without_authorization(self):
        with patch("chefcore.native.subprocess.run") as runner, self.assertRaises(PermissionError):
            consult("codex", "untrusted", {})
        runner.assert_not_called()


class ReceiptTests(unittest.TestCase):
    def test_withheld_then_approved_then_stale_with_trusted_transport_fixture(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "ledger.py"
            source.write_text("print('check')", encoding="utf-8")
            import sys
            gate = Gate(root)
            gate.plan("fx", ["ledger.py"], {"check": [sys.executable, "-B", "ledger.py"]}, ["risk"])
            gate.test("fx", "check", True)
            # A user-supplied transcript cannot attest itself.
            gate.review("fx", "risk", "codex:fake", "approve", {"attested": True})
            self.assertEqual(gate.verify("fx")["verdict"], "WITHHELD")

            def transport(backend, executable, packet, authorized, timeout):
                return NativeResult("native-parent", "native-child", {
                    "decision": "approve", "binding": packet["binding"], "rationale": "Fixture review"
                }, "0" * 64)

            with patch("chefcore.native.consult", side_effect=transport):
                self.assertTrue(review(gate, "fx", "risk", "codex", "unused", True)["attested"])
            self.assertEqual(gate.verify("fx")["verdict"], "APPROVED")
            gate.test("fx", "check", True)
            self.assertEqual(gate.verify("fx")["verdict"], "WITHHELD")
            source.write_text("print('changed')", encoding="utf-8")
            self.assertEqual(gate.verify("fx")["verdict"], "WITHHELD")

    def test_child_cannot_approve_other_revision_or_its_own_work(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "ledger.py").touch()
            gate = Gate(root)
            gate.plan("fx", ["ledger.py"], {}, ["risk"], authors=["codex:child"])
            for override in ({"binding": "wrong"}, {}):
                def transport(backend, executable, packet, authorized, timeout):
                    answer = dict(decision="approve", binding=packet["binding"], rationale="Fixture")
                    return NativeResult("parent", "child", answer | override, "0" * 64)
                with patch("chefcore.native.consult", side_effect=transport), self.assertRaises(ValueError):
                    review(gate, "fx", "risk", "codex", "unused", True)
            self.assertEqual(gate.verify("fx")["verdict"], "WITHHELD")
