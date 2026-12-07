from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from chefcore.recovery import Checkpoints
from examples.native_fx import workflow
from test_workflow030 import fixture_consult


class RecoveryTests(TestCase):
    def test_committed_and_uncertain_dispatch_across_reopen(self):
        with TemporaryDirectory() as folder:
            journal = Checkpoints(folder)
            self.assertEqual(journal.once("one", [1], lambda: 10), 10)
            forbidden = Mock(side_effect=AssertionError)
            reopened = Checkpoints(folder)
            self.assertEqual(reopened.once("one", [1], forbidden), 10)
            with self.assertRaises(ValueError):
                reopened.once("one", [2], forbidden)
            with self.assertRaises(KeyboardInterrupt):
                journal.once("two", [2], Mock(side_effect=KeyboardInterrupt))
            with self.assertRaisesRegex(ValueError, "uncertain outcome"):
                reopened.once("two", [2], forbidden)
            forbidden.assert_not_called()

    def test_resumed_workflow_reuses_sessions_and_refuses_stale_files(self):
        packets = []
        reviewer = Mock(return_value=None)
        with TemporaryDirectory() as folder:
            workflow(folder, fixture_consult(packets), reviewer)
            self.assertEqual(len(packets), 4)
            self.assertEqual(reviewer.call_count, 2)
            resumed = workflow(folder, None, None, resume=True)
            self.assertEqual(resumed["final"]["verdict"], "WITHHELD")
            (Path(folder) / "ledger.py").write_text("# unrelated edit")
            with self.assertRaisesRegex(ValueError, "Files changed"):
                workflow(folder, None, None, resume=True)
