import unittest
from agent import run, DEMO, TOOLS
class AgentTests(unittest.TestCase):
    def test_domain(self):
        result=run()
        self.assertEqual(result["status"],"complete")
        self.assertEqual(result["state"]["gate"]["recommendation"],"NO_GO")
        self.assertEqual(len(result["state"]["gate"]["reasons"]),3)
        good=dict(DEMO,tests=[{"name":"unit","status":"pass"}],findings=[],rollback_tested=True)
        self.assertEqual(run(good)["state"]["gate"]["recommendation"],"READY_FOR_HUMAN_REVIEW")

    def test_budget(self):
        self.assertEqual(run(budget=1)["status"],"budget_exhausted")
    def test_untrusted_selection(self):
        result=run(planner=lambda g,s,r:"arbitrary_command")
        self.assertEqual(result["status"],"complete")
        self.assertTrue(all(t["decision"]=="fallback_invalid_or_unavailable" for t in result["trace"]))
    def test_model_selection(self):
        result=run(planner=lambda g,s,r:r[-1].name)
        self.assertEqual(result["status"],"complete")
        self.assertEqual(result["state"],run()["state"])
    def test_trace(self):
        result=run()
        self.assertEqual(set(t["tool"] for t in result["trace"]),set(t.name for t in TOOLS))
        self.assertTrue(all(t["status"]=="ok" for t in result["trace"]))

    def test_bad_json_values_and_budget(self):
        with self.assertRaises(ValueError): run({"amount":float("nan")})
        with self.assertRaises(ValueError): run(budget=True)
        with self.assertRaises(ValueError): run(budget=1.5)

    def test_invalid_case_returns_trace(self):
        result=run({})
        self.assertEqual(result["status"],"input_error")
        self.assertEqual(result["trace"][-1]["status"],"error")

    def test_invalid_observation_not_in_state(self):
        from agent_core import Tool, execute
        result=execute({},[Tool("bad","Malformed observation",("input",),lambda _:float("inf"))],"test")
        self.assertEqual(result["status"],"input_error")
        self.assertNotIn("bad",result["state"])

    def test_cycle_and_reserved_names(self):
        from agent_core import Tool, execute
        result=execute({},[Tool("a","Blocked",("b",),lambda _:1)],"test")
        self.assertEqual(result["status"],"blocked")
        with self.assertRaises(ValueError):execute({},[Tool("input","Reserved",(),lambda _:1)],"test")

    def test_boolean_evidence_validation(self):
        import copy
        case=copy.deepcopy(DEMO)
        case["rollback_tested"]="false"
        self.assertEqual(run(case)["status"],"input_error")
