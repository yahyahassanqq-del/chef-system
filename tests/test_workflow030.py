import itertools
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from chefcore.gate import Gate
from examples.native_fx import TASK, workflow


def fixture_consult(packets, *, choice="decimal", shared=False):
    identifiers = itertools.count()

    def consult(packet):
        packets.append(packet)
        identity = "test-fixture-" + str(0 if shared else next(identifiers))
        return SimpleNamespace(parent="fixture-parent", child=identity, trace_hash="fixture",
                               answer={"selection": choice,
                                       "claim": "checks" if packet["role"] == "Test Specialist" else "ledger",
                                       "reason": "Fixture covers signs and sub-cent arithmetic"})
    return consult


class NativeWorkflowTests(unittest.TestCase):
    def test_missing_and_sufficient_evidence_in_offline_fixture(self):
        packets = []
        collection = []

        def attest(data, receipt):
            return receipt == {"fixture": True, "bound": data}

        def review(gate, task, role):
            self.assertEqual(gate.verify(task)["verdict"], "WITHHELD")
            data = dict(task=task, role=role, reviewer="offline:" + role, decision="approve")
            scope = gate._snapshot(gate._plan(task))
            receipt = {"fixture": True, "bound": data | {"scope": scope}}
            collection.append(gate.review(receipt=receipt, **data))

        with TemporaryDirectory() as work:
            result = workflow(work, fixture_consult(packets), review,
                              gate_factory=lambda path: Gate(path, attest=attest),
                              evidence_kind="offline test-host fixture")
            self.assertEqual(result["provenance"], "offline test-host fixture")
            self.assertEqual(result["baseline"]["verdict"], "BLOCKED")
            self.assertEqual(result["before_reviews"]["verdict"], "WITHHELD")
            self.assertEqual(result["final"]["verdict"], "APPROVED")
            self.assertEqual([p["stage"] for p in packets],
                             ["proposal", "proposal", "negotiation", "challenge"])
            self.assertTrue(all(e["attested"] for e in collection))
            self.assertEqual(len({e["reviewer"] for e in collection}), 2)
            with open(work + "/ledger.py", "a", encoding="utf8") as changed:
                changed.write("\n# Different scoped bytes\n")
            self.assertEqual(Gate(work).verify(TASK)["verdict"], "BLOCKED")

    def test_rounding_fails_before_review(self):
        def forbidden(*args):
            self.fail("Should not ask reviewers to approve failed checks")
        with TemporaryDirectory() as work:
            result = workflow(work, fixture_consult([], choice="rounded-decimal"), forbidden,
                              evidence_kind="offline test-host fixture")
        self.assertEqual(result["final"]["verdict"], "BLOCKED")
        self.assertIn("failed test subcent", result["final"]["reasons"])

    def test_duplicate_child_is_rejected(self):
        with TemporaryDirectory() as work, self.assertRaisesRegex(ValueError, "session reuse"):
            workflow(work, fixture_consult([], shared=True), None,
                     evidence_kind="offline test-host fixture")

    def test_unresolved_challenge_blocks_materialization(self):
        stub = fixture_consult([])

        def consult(packet):
            result = stub(packet)
            if packet["stage"] == "challenge":
                result.answer["selection"] = "rounded-decimal"
            return result

        with TemporaryDirectory() as work:
            result = workflow(work, consult, None, evidence_kind="offline test-host fixture")
        self.assertEqual(result["final"]["verdict"], "BLOCKED")
        self.assertIn("Unresolved design disagreement", result["reason"])
        self.assertFalse(any(e["data"].get("kind") == "implementation" for e in result["events"]))

    def test_unhashable_choices_are_rejected(self):
        stub = fixture_consult([])

        def consult(packet):
            result = stub(packet)
            result.answer["selection"] = []
            return result

        with TemporaryDirectory() as work, self.assertRaisesRegex(ValueError, "Malformed specialist"):
            workflow(work, consult, None)
