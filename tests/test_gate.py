"""Regression tests for L1 gate: text-filter applicability + fixed patterns.

The fixed patterns were found as false violations by demo/e2e_2023B (a good
2023B artifact must not violate); the bad twins below must still violate.
"""
from __future__ import annotations

import unittest

from engine import gate


def _status(text: str, stage: str, rule_id: str) -> str:
    res = gate.quality_gate(text, stage=stage)
    for r in res["rules"]:
        if r["id"] == rule_id:
            return r["status"]
    return "absent"


class TestTextFilterApplicability(unittest.TestCase):
    GEOMETRY = ("条带覆盖宽度 W(x)=D(x)*cos(a)*sin(p)，相邻重叠率 eta=1-d/W，"
                "贪心布线 34 条测线。")

    def test_family_rule_skipped_without_topic(self) -> None:
        res = gate.quality_gate(self.GEOMETRY, stage="model")
        self.assertNotIn("cumcm.model.0047", [r["id"] for r in res["rules"]])
        self.assertGreaterEqual(res["summary"]["skipped"], 1)

    def test_family_rule_applies_with_topic(self) -> None:
        text = self.GEOMETRY + " 另用 TOPSIS 对方案排序：正负理想解与贴近度。"
        res = gate.quality_gate(text, stage="model")
        self.assertIn("cumcm.model.0047", [r["id"] for r in res["rules"]])


class TestFixedPatterns(unittest.TestCase):
    def test_read_prob_0001_unknown_is_not_violation(self) -> None:
        good = "已知：水深 70 m。未知：测线方案。约束：全覆盖。交付：布设方案。"
        bad = "已知：水深 70 m。未知：测线方案。约束缺失未列。交付：无。"
        self.assertEqual(_status(good, "read_prob", "cumcm.read_prob.0001"), "pass")
        self.assertEqual(_status(bad, "read_prob", "cumcm.read_prob.0001"), "violation")

    def test_read_prob_0030_bare_negation_prefix(self) -> None:
        good = "题型判定：优化（几何覆盖设计），候选方法族：解析几何+贪心构造。未知项已列。"
        bad = "题型判定：优化，未列方法族。"
        self.assertEqual(_status(good, "read_prob", "cumcm.read_prob.0030"), "pass")
        self.assertEqual(_status(bad, "read_prob", "cumcm.read_prob.0030"), "violation")

    def test_optimality_0014_negated_claim(self) -> None:
        good = "受贪心类限制不声称全局最优，该结论仅在策略类内成立。"
        bad = "启发式跑了 1000 次所以是全局最优。"
        self.assertEqual(_status(good, "optimality", "cumcm.optimality.0014"), "pass")
        self.assertEqual(_status(bad, "optimality", "cumcm.optimality.0014"), "violation")

    def test_verify_0011_negated_sharing(self) -> None:
        good = "独立校验：解析与数值双口径复核，且不共享贪心逻辑，偏差<0.01 m。"
        bad = "校验复用了主程序代码。"
        self.assertEqual(_status(good, "verify", "cumcm.verify.0011"), "pass")
        self.assertEqual(_status(bad, "verify", "cumcm.verify.0011"), "violation")

    def test_write_0021_period_suffix_is_not_violation(self) -> None:
        good = "从图 3 可以看到，间距与宽度几乎平行，这说明设计被严格执行。"
        bad = "结果如图 3 所示。"
        self.assertEqual(_status(good, "write", "cumcm.write.0021"), "pass")
        self.assertEqual(_status(bad, "write", "cumcm.write.0021"), "violation")

    def test_read_prob_0002_missing_mention_alone_is_not_violation(self) -> None:
        good = "统计取值范围、分布与缺失率后选择填补策略。"
        bad = "缺失值直接删除，未统计未说明。"
        self.assertEqual(_status(good, "read_prob", "cumcm.read_prob.0002"), "pass")
        self.assertEqual(_status(bad, "read_prob", "cumcm.read_prob.0002"), "violation")


class TestTypesetTocBan(unittest.TestCase):
    """The stdlib must never require a TOC, and must reject TOC commands.

    Pre-v2 `cumcm.typeset.0036` was sourced from a generic LaTeX checklist
    ("计划_6_LaTeX") and demanded `\\tableofcontents`, even listing it as
    passing evidence. Stdlib-guided papers therefore added a 目录, which the
    verified 2023B template (no `\\tableofcontents`) and the official 2026
    electronic-format rules do not allow.
    """

    GOOD = ("排版：正文按 摘要-问题重述-模型建立与求解-模型评价 组织；摘要、关键词、section 编号与 label 均存在；"
            "支撑材料目录结构与各文件对应论文位置见表 3，代码放在 code 目录下。")

    def test_good_paper_passes_without_any_toc(self) -> None:
        self.assertEqual(_status(self.GOOD, "typeset", "cumcm.typeset.0036"), "pass")
        self.assertEqual(_status(self.GOOD, "typeset", "cumcm.typeset.0063"), "pass")

    def test_toc_commands_are_violations(self) -> None:
        for cmd in ("\\tableofcontents", "\\listoffigures", "\\listoftables",
                    "\\addcontentsline{toc}{section}{x}"):
            text = self.GOOD + "\n" + cmd
            self.assertEqual(_status(text, "typeset", "cumcm.typeset.0036"), "violation", cmd)
            self.assertEqual(_status(text, "typeset", "cumcm.typeset.0063"), "violation", cmd)

    def test_bare_toc_heading_is_violation(self) -> None:
        self.assertEqual(_status(self.GOOD + "\n目 录\n", "typeset",
                                "cumcm.typeset.0063"), "violation")
        self.assertEqual(_status(self.GOOD + "\n\\section{目录}\n", "typeset",
                                "cumcm.typeset.0063"), "violation")

    def test_prose_mention_of_dirlu_is_not_violation(self) -> None:
        prose = "支撑材料目录 / 文件与复现步骤见附录 B，代码在 code 目录下；摘要、关键词与附录已齐全。"
        self.assertEqual(_status(prose, "typeset", "cumcm.typeset.0036"), "pass")
        self.assertEqual(_status(prose, "typeset", "cumcm.typeset.0063"), "pass")


class TestStep1RuleFixes(unittest.TestCase):
    """Regression suite for Step 1 high-risk rule fixes."""

    def test_optimality_0034_conditional_phrasing_passes(self) -> None:
        good = "在一定条件下该策略近似最优，误差范围内结论成立。"
        bad = "该策略一定最优，必然成立。"
        self.assertEqual(_status(good, "optimality", "cumcm.optimality.0034"), "pass")
        self.assertEqual(_status(bad, "optimality", "cumcm.optimality.0034"), "violation")

    def test_submit_0026_anonymity_and_commitment_page(self) -> None:
        good = "电子版第一页为摘要专用页，不含承诺书和编号专用页，摘要页、正文及支撑材料均无身份信息。"
        bad_wrong_scope = "电子版除摘要页外不含身份信息。"
        bad_cover = "电子版论文包含承诺书和编号专用页。"
        self.assertEqual(_status(good, "submit", "cumcm.submit.0026"), "pass")
        self.assertEqual(_status(bad_wrong_scope, "submit", "cumcm.submit.0026"), "violation")
        self.assertEqual(_status(bad_cover, "submit", "cumcm.submit.0026"), "violation")

    def test_verify_0013_reproducible_multi_seed_passes(self) -> None:
        good = "为保证可复现固定 seed 列表并跑 10 组独立种子，报告 best/median/worst 区间。"
        bad = "仅固定 seed=42 跑一次得到最优结果。"
        self.assertEqual(_status(good, "verify", "cumcm.verify.0013"), "pass")
        self.assertEqual(_status(bad, "verify", "cumcm.verify.0013"), "violation")

    def test_write_0021_analytical_sentence_with_shoushi_passes(self) -> None:
        good = "如图 3 所示，从中可以看到间距与宽度几乎平行，这说明设计被严格执行。"
        bad = "结果如图 3 所示。"
        self.assertEqual(_status(good, "write", "cumcm.write.0021"), "pass")
        self.assertEqual(_status(bad, "write", "cumcm.write.0021"), "violation")

    def test_typeset_0059_skips_non_3d_papers(self) -> None:
        non_3d = "正文采用三线表和折线图展示 ARIMA 时间序列预测误差与残差检验结果。"
        bad_3d = "海底地形高程仅用等高线平面图展示。"
        good_3d = "海底地形高程使用 plot_surface 三维曲面并配 colorbar 与视角说明。"
        self.assertEqual(_status(non_3d, "typeset", "cumcm.typeset.0059"), "absent")
        self.assertEqual(_status(bad_3d, "typeset", "cumcm.typeset.0059"), "violation")
        self.assertEqual(_status(good_3d, "typeset", "cumcm.typeset.0059"), "pass")

    def test_typeset_0060_allows_extensionless_latex_and_blocks_png(self) -> None:
        good_extless = r"正文插图采用 \includegraphics[width=0.8\linewidth]{fig1}。"
        good_pdf = r"正文插图采用 \includegraphics{fig1.pdf}。"
        bad_png = r"正文插图采用 \includegraphics{fig1.png}。"
        self.assertEqual(_status(good_extless, "typeset", "cumcm.typeset.0060"), "pass")
        self.assertEqual(_status(good_pdf, "typeset", "cumcm.typeset.0060"), "pass")
        self.assertEqual(_status(bad_png, "typeset", "cumcm.typeset.0060"), "violation")


if __name__ == "__main__":
    unittest.main()
