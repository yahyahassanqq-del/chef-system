import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from examples.evaluate import evaluate
from examples.fx_review import demo


class EvaluationTests(unittest.TestCase):
    def test_fee_review_cannot_approve_without_an_independent_reviewer(self):
        with TemporaryDirectory() as directory:
            results = demo(Path(directory))
        self.assertEqual(results["initial"]["verdict"], "BLOCKED")
        self.assertEqual(results["initial"], results["reopened"])
        self.assertNotEqual(results["after_edit"]["scope"], results["initial"]["scope"])
        self.assertEqual(results["after_checks"]["verdict"], "WITHHELD")
        self.assertEqual(results["after_checks"]["reasons"], ["missing independent review risk"])

    def test_seeded_defects_and_clean_control(self):
        results = evaluate()
        self.assertEqual([row["failed_checks"] for row in results], [0,1,2,2,0,0,0,0])
        self.assertTrue(all(row["real_model_calls"] == 0 for row in results))
