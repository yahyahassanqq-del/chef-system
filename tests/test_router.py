import unittest
from chefcore.router import route


class RouterTests(unittest.TestCase):
    def test_quick_uses_one_agent(self):
        result = route("Fix a typo")
        self.assertEqual(result["mode"], "QUICK")
        self.assertEqual(result["roles"], ["Executive Chef"])

    def test_modes_and_signals(self):
        cases = [("unclear parser", {}, "ADVISE"), ("competing ideas", {}, "COUNCIL"),
                 ("implement features", {"affected_files":5}, "BUILD"), ("failing test", {}, "DEBUG"),
                 ("inspect invoices", {}, "AUDIT"), ("architecture", {"complexity":"high"}, "DEEP"),
                 ("investigate compression", {}, "RESEARCH")]
        for text,signals,wanted in cases:
            with self.subTest(mode=wanted):
                self.assertEqual(route(text,**signals)["mode"],wanted)

    def test_risk_cannot_be_suppressed_by_explicit_quick(self):
        result = route("financial rounding","QUICK",financial=False)
        self.assertTrue(result["requires_risk_review"])
        self.assertIn("Risk Inspector",result["roles"])

    def test_resources_and_escalation(self):
        self.assertEqual(route("competing ideas",resources="limited")["mode"],"ADVISE")
        self.assertIn("Chef Advisor",route("retry", failures=2)["roles"])

    def test_custom_roles_have_bounded_permissions(self):
        role = {"responsibility":"Check UI", "capabilities":["ui"],"permissions":["propose"],"limitations":["Read only"]}
        policy = {"roles":{"UX":role},"mode_roles":{"AUDIT":["UX"]}}
        self.assertIn("UX",route("inspect UI",policy=policy)["roles"])
        role["permissions"]=["execute"]
        with self.assertRaises(ValueError):
            route("inspect UI",policy=policy)
