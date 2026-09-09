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
        self.assertEqual(set(r["decisions"]), {"weights_sum", "probabilities_sum", "scores_range", "residual_whiteness"})
        self.assertFalse(r["decisions"]["probabilities_sum"]["applicable"])

    def test_run_executable_check_pass(self) -> None:
        r = _inner(self.mcp.hand_run_executable_check(
            {"checker": "weights_sum", "input": {"weights": [0.4, 0.35, 0.25]}, "rule_id": "cumcm.model.0046"}))
        self.assertEqual(r["status"], "pass")
        self.assertEqual(r["kind"], "executable")
        self.assertEqual(r["rule_id"], "cumcm.model.0046")

    def test_run_executable_check_error(self) -> None:
        r = _inner(self.mcp.hand_run_executable_check({"checker": "nope", "input": {}}))
        self.assertEqual(r["status"], "error")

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
