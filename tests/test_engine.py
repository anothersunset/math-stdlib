"""Feedback-loop unit tests for the rule stdlib engine.

Zero third-party dependencies: runnable with either

    python -m unittest discover -s tests -v
    python -m pytest tests            # if pytest is installed

Covers the parse/validate/render (schema), the index, the Unix-pipe composition,
the self-learning loop, and the output quality gate / stdlib audit (gate).
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from engine import schema, index, pipe, learn, gate  # noqa: E402

SAMPLE = """---
description: 读题-问题清单分解
globs: *.py,*.tex,*.md
---

# 读题-问题清单分解

开题先建立每问的可执行契约。

<rule>
name: cumcm.read_prob.0001
description: 把每问的已知/求/约束/交付列成清单
status: active
domain: cumcm
stage: read_prob
priority: P1
version: 1
source: 总纲_3.1_读题
filters:
  - type: event
    pattern: read_prob
actions:
  - type: instruct
    bullet: |
      逐句读题面，把每一问的「已知 / 求 / 约束 / 交付」写成清单。
  - type: check
    pass_pattern: 已知.*求.*约束.*交付
    fail_pattern: 已知|求|约束|交付.*(缺失|未列)
    message: 问题清单不完整，先补齐四要素再动手。
examples:
  - input: |
      一问要求设计航线使覆盖最深，只写'求航线'
    output: |
      已知：测线几何/覆盖规则；求：航线参数；约束：重叠率、地形限制
tags: [cumcm, read_prob, checklist]
</rule>
"""


class TestSchema(unittest.TestCase):
    def test_parse_rule(self):
        r = schema.parse_rule(SAMPLE, path="x.mdc")
        self.assertIsNotNone(r)
        self.assertEqual(r.name, "cumcm.read_prob.0001")
        self.assertEqual(r.stage, "read_prob")
        self.assertEqual(r.priority, "P1")
        self.assertEqual(r.status, "active")
        self.assertGreaterEqual(len(r.actions), 1)
        self.assertIn("cumcm", r.tags)

    def test_validate_ok(self):
        r = schema.parse_rule(SAMPLE, path="x.mdc")
        self.assertEqual(schema.validate(r), [])

    def test_render_context(self):
        r = schema.parse_rule(SAMPLE, path="x.mdc")
        out = schema.render_context([r])
        self.assertIn("读题-问题清单分解", out)
        self.assertIn("instruct", out)
        self.assertIn("check", out)


class TestIndex(unittest.TestCase):
    def test_query_returns_active_rules(self):
        rules = index.query(domain="cumcm", include_drafts=True)
        self.assertGreaterEqual(len(rules), 29)

    def test_query_filter_stage(self):
        rules = index.query(stage="read_prob", domain="cumcm", include_drafts=True)
        self.assertTrue(rules)
        self.assertTrue(all(r.get("stage") == "read_prob" for r in rules))

    def test_audit_ok(self):
        res = gate.audit()
        self.assertTrue(res["ok"], res["errors"])


class TestPipe(unittest.TestCase):
    def test_chain_accumulates(self):
        out = pipe.chain(["read_prob", "solve"], domain="cumcm")
        self.assertIn("=== STAGE: read_prob", out)
        self.assertIn("=== STAGE: solve", out)
        self.assertLess(out.index("=== STAGE: read_prob"), out.index("=== STAGE: solve"))

    def test_stage_labels(self):
        out = pipe.chain(["verify"], domain="cumcm")
        self.assertIn("独立校验", out)


class TestQualityGate(unittest.TestCase):
    GOOD = "已知：测线几何/覆盖规则；求：航线参数；约束：重叠率、地形限制。用解析式独立复核，偏差<1e-10，多组种子给出 best/median/worst。"
    BAD = "求航线，结果最佳，固定seed跑一次。"

    def test_gate_pass(self):
        res = gate.quality_gate(self.GOOD, stage="verify", domain="cumcm")
        self.assertEqual(res["summary"]["violation"], 0, res["rules"])

    def test_gate_violation(self):
        res = gate.quality_gate(self.BAD, stage="verify", domain="cumcm")
        self.assertGreaterEqual(res["summary"]["violation"], 1)

    def test_gate_empty_rejected(self):
        with self.assertRaises(ValueError):
            gate.quality_gate("", domain="cumcm")


class TestLearn(unittest.TestCase):
    def test_learn_writes_draft(self):
        import tempfile
        out_dir = tempfile.mkdtemp()
        log_dir = tempfile.mkdtemp()
        old_drafts = learn.DRAFTS_DIR
        old_log = learn.LOG_DIR
        learn.DRAFTS_DIR = out_dir
        learn.LOG_DIR = log_dir
        try:
            r = learn.learn(kind="success", stage="verify", name="测试经验",
                            evidence="用独立程序复核，偏差<1e-10", domain="cumcm")
            self.assertTrue(os.path.exists(r["path"]))
            self.assertEqual(r["applied"], False)
            parsed = schema.load(r["path"])
            self.assertIsNotNone(parsed)
            self.assertEqual(parsed.status, "draft")
        finally:
            learn.DRAFTS_DIR = old_drafts
            learn.LOG_DIR = old_log


if __name__ == "__main__":
    unittest.main()
