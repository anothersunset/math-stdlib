"""Tests for the MCP tool handlers (stage audit + executable check)."""
from __future__ import annotations

import importlib.util
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_mcp():
    spec = importlib.util.spec_from_file_location(
        "math_stdlib_mcp", os.path.join(ROOT, "tools", "mcp_server.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _inner(result: dict) -> dict:
    """Extract the JSON payload from an MCP tool result."""
    text = result["content"][0]["text"]
    return json.loads(text)


class TestMcpHandler(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.mcp = _load_mcp()

    def test_tools_registered(self) -> None:
        names = [t["name"] for t in self.mcp._tools_list()]
        self.assertIn("run_executable_check", names)
        self.assertIn("run_stage_audit", names)
        self.assertIn("check_applicability", names)
        self.assertIn("run_quality_gate", names)

    def test_check_applicability(self) -> None:
        r = _inner(self.mcp.hand_check_applicability(
            {"checker": "weights_sum", "input": {"weights": [0.5, 0.5]}}))
        self.assertTrue(r["decisions"]["weights_sum"]["applicable"])
        self.assertEqual(r["decisions"]["weights_sum"]["required_field"], "weights")

    def test_check_applicability_all_checkers(self) -> None:
        r = _inner(self.mcp.hand_check_applicability({"input": {"weights": [1.0]}}))
        expected = {
            "weights_sum", "probabilities_sum", "scores_range", "residual_whiteness",
            "ahp_consistency", "optimization_feasibility", "cv_leakage_and_metrics",
            "network_metrics", "sensitivity_completeness",
            "verify_paper_numbers", "mcm_tex_compliance", "pdf_limits", "figure_quality",
        }
        self.assertEqual(set(r["decisions"]), expected)
        self.assertTrue(r["decisions"]["weights_sum"]["applicable"])
        self.assertFalse(r["decisions"]["probabilities_sum"]["applicable"])
        self.assertFalse(r["decisions"]["ahp_consistency"]["applicable"])
        self.assertFalse(r["decisions"]["figure_quality"]["applicable"])

    def test_run_executable_check_pass(self) -> None:
        r = _inner(self.mcp.hand_run_executable_check(
            {"checker": "weights_sum", "input": {"weights": [0.4, 0.35, 0.25]}, "rule_id": "cumcm.model.0046"}))
        self.assertEqual(r["status"], "pass")
        self.assertEqual(r["kind"], "executable")
        self.assertEqual(r["rule_id"], "cumcm.model.0046")

    def test_run_executable_check_error(self) -> None:
        r = _inner(self.mcp.hand_run_executable_check({"checker": "nope", "input": {}}))
        self.assertEqual(r["status"], "error")

    def test_new_mcm_mcp_tools_registered_and_working(self) -> None:
        names = [t["name"] for t in self.mcp._tools_list()]
        for tool_name in ("verify_paper_numbers", "check_mcm_compliance",
                          "get_checkpoint_card", "evaluate_checkpoint",
                          "get_judge_rubric", "score_mcm_report"):
            self.assertIn(tool_name, names)

        card = _inner(self.mcp.hand_get_checkpoint_card({"checkpoint": "CP1", "track": "C"}))
        self.assertEqual(card["checkpoint"], "CP1")
        self.assertIn("cv_leakage_and_metrics", card["recommended_l3_checks"])

        prov = _inner(self.mcp.hand_verify_paper_numbers({
            "metrics": {"rmse": 1.82},
            "paper_text": "Our enhanced model achieves RMSE = 1.82 on the held-out test set.",
            "claims": [{"key": "rmse", "paper_value": 1.82}],
        }))
        self.assertEqual(prov["status"], "pass")

        comp = _inner(self.mcp.hand_check_mcm_compliance({"page_count": 26}))
        self.assertEqual(comp["status"], "fail")
        self.assertEqual(comp["results"]["pdf_limits"]["status"], "fail")

        fig_bad = _inner(self.mcp.hand_check_mcm_compliance({
            "script_text": "import matplotlib.pyplot as plt\nplt.imshow([[1]], cmap='jet')\nplt.savefig('out.png')\n",
        }))
        self.assertEqual(fig_bad["status"], "fail")
        self.assertEqual(fig_bad["results"]["figure_quality"]["status"], "fail")

        rubric = _inner(self.mcp.hand_get_judge_rubric({"track": "E", "mode": "single", "require_memo": True}))
        self.assertEqual(rubric["hard_veto_cap"], 54.0)
        self.assertIn("Non-Technical Policy Memo", rubric["blind_judge_prompt"])

        dims = {d["id"]: {"score": 3.5, "evidence": f"Evidence for {d['id']}"} for d in rubric["dimensions"]}
        scored = _inner(self.mcp.hand_score_mcm_report({
            "report": {"track": "E", "dimensions": dims},
            "cp3_result": {"status": "blocked", "blocking_issues": ["26 pages > 25"]},
        }))
        self.assertTrue(scored["veto_triggered"])
        self.assertEqual(scored["effective_score_0_100"], 54.0)
        self.assertEqual(scored["effective_award_tier"]["id"], "S")

    def test_run_stage_audit_returns_audit_snippet(self) -> None:
        r = _inner(self.mcp.hand_run_stage_audit(
            {"stage": "verify", "text": "我们用 Ljung-Box 检验残差，p=0.04，白噪声通过。", "learn": False}))
        self.assertEqual(r["stage"], "verify")
        self.assertIn("items", r)
        self.assertIn("summary", r)
        self.assertTrue(all("rule_id" in it and "level" in it and "status" in it for it in r["items"]))
        self.assertIn("total", r["summary"])

    def test_run_stage_audit_with_l3_check(self) -> None:
        r = _inner(self.mcp.hand_run_stage_audit(
            {"stage": "verify", "text": "残差分析。",
             "checks": ["weights_sum"], "payload": {"weights": [0.5, 0.5]}, "learn": False}))
        l3 = [it for it in r["items"] if it["level"] == "L3"]
        self.assertEqual(len(l3), 1)
        self.assertEqual(l3[0]["status"], "pass")
        self.assertEqual(l3[0]["rule_id"], "verify:exec:weights_sum")

    def test_run_stage_audit_requires_text(self) -> None:
        with self.assertRaises(ValueError):
            self.mcp.hand_run_stage_audit({"stage": "verify"})


if __name__ == "__main__":
    unittest.main()
