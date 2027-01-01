"""Tests for Step 3: Track C/D/E L3 checkers (Q3 >=3 pass & >=3 fail, Q5 applicability,
evidence schema conformance), real PDF byte scan, and hard-blocking CP1/CP2/CP3 checkpoints.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest

from checks import run
from engine import checkpoints
from tests._schema_validator import make_validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GOOD_MCM_TEX = r"""
\documentclass{article}
\author{Team \#2601234}
\begin{document}
\begin{abstract}
Executive summary: RMSE drops to \MetricRMSE{} (24.5\% improvement).
\end{abstract}
\tableofcontents
\section{Introduction}\label{sec:intro}
As shown in Section~\ref{sec:intro} and Figure~\ref{fig:flow}, our pipeline converges.
\begin{figure}
\includegraphics[width=0.8\linewidth]{figures/model_overview.pdf}
\label{fig:flow}
\end{figure}
\begin{thebibliography}{9}
\bibitem{ref1} Author, Harvard University Press, 2024.
\end{thebibliography}
\section*{Report on Use of AI}
We used Claude for code refactoring and verified every script manually.
\end{document}
"""


def _make_minimal_pdf(num_pages: int) -> bytes:
    """Create a valid minimal PDF with `num_pages` page objects for pure-stdlib scan testing."""
    pages = b"".join(f"{i+3} 0 obj\n<< /Type /Page /Parent 2 0 R >>\nendobj\n".encode() for i in range(num_pages))
    return b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n2 0 obj\n<< /Type /Pages /Count " + str(num_pages).encode() + b" >>\nendobj\n" + pages + b"%%EOF\n"


class TestNewL3Q3MatrixAndSchema(unittest.TestCase):
    """Every new L3 checker must have >=3 pass, >=3 fail, Q5 applicability, and valid evidence schema."""

    @classmethod
    def setUpClass(cls) -> None:
        with open(os.path.join(ROOT, "specs", "contracts", "evidence.schema.json"), encoding="utf-8") as fh:
            cls.v = make_validator(json.load(fh))

    CASES = {
        "ahp_consistency": {
            "rule_id": "core.model.0005",
            "pass": [
                {"matrix": [[1, 2], [0.5, 1]]},
                {"matrix": [[1, 2, 4], [0.5, 1, 2], [0.25, 0.5, 1]]},
                {"matrix": [[1, 3, 5, 7], [1/3, 1, 2, 4], [1/5, 0.5, 1, 2], [1/7, 0.25, 0.5, 1]]},
            ],
            "fail": [
                # Severe intransitivity: A>>B, B>>C, C>>A -> CR >> 0.1
                {"matrix": [[1, 9, 1/9], [1/9, 1, 9], [9, 1/9, 1]]},
                # Non-reciprocal
                {"matrix": [[1, 3, 5], [3, 1, 2], [0.2, 0.5, 1]]},
                # Non-positive entry
                {"matrix": [[1, -2], [-0.5, 1]]},
            ],
            "not_applicable": {"matrix": [[1]]},
        },
        "optimization_feasibility": {
            "rule_id": "core.solve.0002",
            "pass": [
                {"solution": {"x": 2, "y": 3}, "constraints": [{"name": "cap", "coeffs": {"x": 1, "y": 2}, "op": "<=", "rhs": 8}], "integer_vars": ["x", "y"]},
                {"solution": [1.0, 2.0], "constraints": [{"name": "bal", "coeffs": [1, 1], "op": "==", "rhs": 3.0}]},
                {"solution": {"x": 5}, "constraints": [{"name": "lb", "lhs": 5, "op": ">=", "rhs": 4}], "objective": 102.0, "bound": 100.0, "max_gap": 0.05},
            ],
            "fail": [
                {"solution": {"x": 5, "y": 5}, "constraints": [{"name": "cap", "coeffs": {"x": 1, "y": 1}, "op": "<=", "rhs": 8}]},
                {"solution": {"x": 2.4}, "constraints": [{"name": "ok", "lhs": 2.4, "op": "<=", "rhs": 5}], "integer_vars": ["x"]},
                {"solution": {"x": 5}, "constraints": [{"name": "ok", "lhs": 5, "op": ">=", "rhs": 1}], "objective": 150.0, "bound": 100.0, "max_gap": 0.05},
            ],
            "not_applicable": {"solution": {"x": 1}},
        },
        "cv_leakage_and_metrics": {
            "rule_id": "core.verify.0003",
            "pass": [
                {"y_true": [1.0, 2.0, 3.0, 4.0], "y_pred": [1.1, 1.9, 3.1, 3.9], "train_ids": [1, 2, 3], "test_ids": [4, 5, 6], "temporal": True},
                {"y_true": [10.0, 20.0, 30.0], "y_pred": [10.0, 20.0, 30.0], "reported": {"rmse": 0.0, "mae": 0.0, "r2": 1.0}},
                {"y_true": [2.0, 4.0, 6.0], "y_pred": [2.1, 3.9, 6.0], "baseline_rmse": 1.0},
            ],
            "fail": [
                # Overlap leakage
                {"y_true": [1.0, 2.0], "y_pred": [1.0, 2.0], "train_ids": [1, 2, 3], "test_ids": [3, 4]},
                # Temporal leakage
                {"y_true": [1.0, 2.0], "y_pred": [1.0, 2.0], "train_ids": [2020, 2023], "test_ids": [2022, 2024], "temporal": True},
                # Fabricated reported RMSE
                {"y_true": [1.0, 2.0, 3.0], "y_pred": [5.0, 6.0, 7.0], "reported": {"rmse": 0.01}},
            ],
            "not_applicable": {"y_true": [1.0], "y_pred": [1.0]},
        },
        "network_metrics": {
            "rule_id": "core.model.0006",
            "pass": [
                {"nodes": ["A", "B", "C"], "edges": [["A", "B"], ["B", "C"]], "require_connected": True},
                {"nodes": [1, 2, 3, 4], "edges": [[1, 2], [2, 3], [3, 4], [4, 1]], "reported": {"num_nodes": 4, "num_edges": 4, "avg_degree": 2.0}},
                {"nodes": ["a", "b", "c"], "edges": [["a", "b"], ["b", "c"]], "robustness_curve": [{"removed_frac": 0.0, "giant_component_ratio": 1.0}, {"removed_frac": 0.5, "giant_component_ratio": 0.5}]},
            ],
            "fail": [
                # Disconnected when connectivity required
                {"nodes": ["A", "B", "C"], "edges": [["A", "B"]], "require_connected": True},
                # Edge references missing node
                {"nodes": ["A", "B"], "edges": [["A", "Z"]]},
                # Non-monotone attack curve
                {"nodes": ["A", "B"], "edges": [["A", "B"]], "robustness_curve": [{"removed_frac": 0.1, "giant_component_ratio": 0.4}, {"removed_frac": 0.5, "giant_component_ratio": 0.9}]},
            ],
            "not_applicable": {"nodes": [], "edges": []},
        },
        "sensitivity_completeness": {
            "rule_id": "core.verify.0004",
            "pass": [
                {"experiments": [{"param": "alpha", "levels": [0.8, 1.0, 1.2], "outputs": [10.0, 12.0, 14.5]}, {"param": "beta", "levels": [1, 2, 3], "outputs": [11.5, 12.0, 12.8]}]},
                {"experiments": [{"param": "w1", "levels": [-0.1, 0.0, 0.1], "outputs": [0.71, 0.75, 0.78]}, {"param": "w2", "levels": [-0.1, 0.0, 0.1], "outputs": [0.74, 0.75, 0.76]}]},
                {"experiments": [{"param": "k", "levels": [3, 5, 7, 9], "outputs": [1.8, 1.5, 1.6, 1.9]}, {"param": "lr", "levels": [0.01, 0.05, 0.1], "outputs": [1.7, 1.5, 1.8]}]},
            ],
            "fail": [
                # Only 1 parameter
                {"experiments": [{"param": "alpha", "levels": [0.8, 1.0, 1.2], "outputs": [10.0, 12.0, 14.5]}]},
                # Only 2 levels
                {"experiments": [{"param": "alpha", "levels": [0.8, 1.2], "outputs": [10.0, 14.0]}, {"param": "beta", "levels": [1, 2, 3], "outputs": [1, 2, 3]}]},
                # Constant placeholder outputs
                {"experiments": [{"param": "alpha", "levels": [0.8, 1.0, 1.2], "outputs": [5.0, 5.0, 5.0]}, {"param": "beta", "levels": [1, 2, 3], "outputs": [5.0, 5.0, 5.0]}]},
            ],
            "not_applicable": {"experiments": []},
        },
        "verify_paper_numbers": {
            "rule_id": "core.verify.0002",
            "pass": [
                {"metrics": {"model": {"rmse": 1.82}}, "paper_text": "Achieves RMSE = 1.82.", "claims": [{"key": "model.rmse", "paper_value": 1.82}]},
                {"metrics": {"rmse": 1.82, "gain": 0.245}, "numbers_tex": r"\newcommand{\MetricRMSE}{1.82}\newcommand{\MetricGain}{24.5\%}", "macro_map": {"MetricRMSE": "rmse", "MetricGain": "gain"}, "paper_text": r"RMSE=\MetricRMSE, gain=\MetricGain."},
                {"metrics": {"coverage": 0.986}, "paper_text": "Coverage reached 98.6% across the grid.", "required_keys": ["coverage"]},
            ],
            "fail": [
                # Fabricated claim mismatch
                {"metrics": {"rmse": 1.82}, "paper_text": "RMSE = 0.05.", "claims": [{"key": "rmse", "paper_value": 0.05}]},
                # Macro disagrees with metrics.json
                {"metrics": {"rmse": 1.82}, "numbers_tex": r"\newcommand{\MetricRMSE}{0.99}", "macro_map": {"MetricRMSE": "rmse"}, "paper_text": r"\MetricRMSE"},
                # Required key missing from paper text
                {"metrics": {"rmse": 1.82}, "paper_text": "Our model performed well.", "required_keys": ["rmse"]},
            ],
            "not_applicable": {"metrics": {}},
        },
        "mcm_tex_compliance": {
            "rule_id": "mcm.typeset.0001",
            "pass": [
                {"tex_text": GOOD_MCM_TEX},
                {"tex_text": GOOD_MCM_TEX + "\n\\section{Memorandum to Policy Makers}\nActionable recommendations.", "require_memo": True},
                {"tex_text": GOOD_MCM_TEX.replace("model_overview.pdf", "satellite_bg.png} % raster-ok")},
            ],
            "fail": [
                # Identity leak before references
                {"tex_text": GOOD_MCM_TEX.replace("Team \\#2601234", "John Doe, Tsinghua University")},
                # Raster PNG without raster-ok
                {"tex_text": GOOD_MCM_TEX.replace("model_overview.pdf", "chart.png")},
                # Broken ref + TODO
                {"tex_text": GOOD_MCM_TEX + "\nSee Figure~\\ref{fig:nonexistent}. TODO finish."},
            ],
            "not_applicable": {"tex_text": ""},
        },
        "pdf_limits": {
            "rule_id": "mcm.submit.0001",
            "pass": [
                {"page_count": 20, "size_mb": 4.2},
                {"page_count": 25, "size_mb": 19.9},
                {"page_count": 18},
            ],
            "fail": [
                {"page_count": 26, "size_mb": 3.0},
                {"page_count": 24, "size_mb": 21.5},
                {"page_count": 0},
            ],
            "not_applicable": {},
        },
    }

    def test_q3_matrix_q5_and_schema_for_all_new_checkers(self) -> None:
        for checker, spec in self.CASES.items():
            rid = spec["rule_id"]
            with self.subTest(checker=checker):
                self.assertGreaterEqual(len(spec["pass"]), 3)
                self.assertGreaterEqual(len(spec["fail"]), 3)
                for p in spec["pass"]:
                    res = run(checker, p, rule_id=rid)
                    self.assertEqual(res["status"], "pass", f"{checker} pass failed: {res}")
                    self.v.validate(res)
                for f in spec["fail"]:
                    res = run(checker, f, rule_id=rid)
                    self.assertEqual(res["status"], "fail", f"{checker} fail did not fail: {res}")
                    self.v.validate(res)
                na = run(checker, spec["not_applicable"], rule_id=rid)
                self.assertEqual(na["status"], "error")
                self.assertFalse(na["evidence"]["applicability"]["applicable"])
                self.v.validate(na)

    def test_pdf_limits_reads_real_pdf_file_pages(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ok_pdf = os.path.join(td, "ok_25.pdf")
            bad_pdf = os.path.join(td, "bad_26.pdf")
            with open(ok_pdf, "wb") as fh:
                fh.write(_make_minimal_pdf(25))
            with open(bad_pdf, "wb") as fh:
                fh.write(_make_minimal_pdf(26))
            r_ok = run("pdf_limits", {"pdf_path": ok_pdf})
            r_bad = run("pdf_limits", {"pdf_path": bad_pdf})
            self.assertEqual(r_ok["status"], "pass")
            self.assertEqual(r_ok["evidence"]["page_count"], 25)
            self.assertEqual(r_bad["status"], "fail")
            self.assertEqual(r_bad["evidence"]["page_count"], 26)

    def test_ljung_box_pvalue_present_in_residual_whiteness(self) -> None:
        res = run("residual_whiteness", {
            "residuals": [-0.73, 0.69, 0.52, -0.49, -0.01, -0.10, 0.30, 0.58, -0.81, -0.94, 0.67, -0.13],
            "max_lag": 3,
        })
        self.assertEqual(res["status"], "pass")
        self.assertIn("ljung_box_q", res["evidence"])
        self.assertGreater(res["evidence"]["p_value"], 0.05)


class TestCheckpointsHardBlocking(unittest.TestCase):
    def test_cp1_pass_and_block(self) -> None:
        good = {
            "track": "C",
            "problem_restatement": "Forecast medal counts from historical Olympics panel data.",
            "candidate_models": [{"name": "Ridge", "pros": "interpretable", "cons": "linear"},
                                 {"name": "LightGBM", "pros": "nonlinear", "cons": "tuning"}],
            "selection_reason": "LightGBM captures host-nation interactions with SHAP explainability.",
            "model_evolution": {"baseline": "Ridge regression", "enhanced": "Temporal CV LightGBM + conformal intervals"},
            "assumptions": [{"assumption": "Host effect persists across cycles", "justification": "Empirically positive in 1996-2024 data"},
                            {"assumption": "Event mix changes smoothly", "justification": "IOC announces changes 4 years ahead"}],
            "variables_and_constraints": "y_{i,t}: medals, non-negative integer constraints.",
            "planned_l3_checks": ["cv_leakage_and_metrics", "sensitivity_completeness"],
        }
        self.assertEqual(checkpoints.evaluate_checkpoint("CP1", good)["status"], "pass")
        bad = dict(good, assumptions=[{"assumption": "No justification", "justification": ""}])
        res_bad = checkpoints.evaluate_checkpoint("CP1", bad)
        self.assertEqual(res_bad["status"], "blocked")
        self.assertTrue(any("assumptions" in msg for msg in res_bad["blocking_issues"]))

    def test_cp2_blocks_without_code_log_and_passes_with_real_l3(self) -> None:
        good = {
            "metrics": {"baseline_rmse": 2.41, "enhanced_rmse": 1.82},
            "code_run_log": "python src/train.py -> exit 0, RMSE=1.82",
            "baseline_comparison": "Enhanced reduces RMSE by 24.5% (2.41 -> 1.82).",
            "l3_inputs": {
                "cv_leakage_and_metrics": {
                    "y_true": [1.0, 2.0, 3.0, 4.0],
                    "y_pred": [1.1, 1.9, 3.1, 3.9],
                    "train_ids": [2012, 2016],
                    "test_ids": [2020, 2024],
                    "temporal": True,
                }
            },
            "sensitivity_experiments": [
                {"param": "lr", "levels": [0.01, 0.05, 0.1], "outputs": [1.9, 1.82, 1.87]},
                {"param": "depth", "levels": [3, 5, 7], "outputs": [1.95, 1.82, 1.89]},
            ],
        }
        self.assertEqual(checkpoints.evaluate_checkpoint("CP2", good)["status"], "pass")
        no_log = dict(good, code_run_log="")
        self.assertEqual(checkpoints.evaluate_checkpoint("CP2", no_log)["status"], "blocked")

    def test_cp3_enforces_provenance_compliance_and_strict_25_pages(self) -> None:
        clean_fig_script = (
            "from plot_style import apply_mcm_style, save_vector_pdf\n"
            "import matplotlib.pyplot as plt\n"
            "apply_mcm_style()\n"
            "fig, ax = plt.subplots(figsize=(6.4, 3.6))\n"
            "ax.plot([1, 2], [3, 4])\n"
            "ax.set_xlabel('Time (yr)')\n"
            "ax.set_ylabel('Score')\n"
            "save_vector_pdf(fig, 'figures/fig2.pdf')\n"
        )
        good = {
            "number_provenance": {
                "metrics": {"rmse": 1.82},
                "numbers_tex": r"\newcommand{\MetricRMSE}{1.82}",
                "macro_map": {"MetricRMSE": "rmse"},
                "paper_text": GOOD_MCM_TEX,
            },
            "tex_compliance": {"tex_text": GOOD_MCM_TEX},
            "figure_quality": {"script_text": clean_fig_script},
            "pdf_limits": {"page_count": 25, "size_mb": 5.1},
            "visual_qa_checked": True,
            "summary_sheet_checked": True,
            "ai_report_checked": True,
        }
        self.assertEqual(checkpoints.evaluate_checkpoint("CP3", good)["status"], "pass")

        over_25 = dict(good, pdf_limits={"page_count": 26, "max_pages": 30})
        res = checkpoints.evaluate_checkpoint("CP3", over_25)
        self.assertEqual(res["status"], "blocked")
        self.assertEqual(res["l3_results"]["pdf_limits"]["evidence"]["max_pages"], 25)

        no_vqa = dict(good, visual_qa_checked=False)
        res_vqa = checkpoints.evaluate_checkpoint("CP3", no_vqa)
        self.assertEqual(res_vqa["status"], "blocked")
        self.assertTrue(any("visual_qa_checked" in b for b in res_vqa["blocking_issues"]))

        bad_fig = dict(good, figure_quality={"script_text": "import matplotlib.pyplot as plt\nplt.savefig('bad.png')\n"})
        res_fig = checkpoints.evaluate_checkpoint("CP3", bad_fig)
        self.assertEqual(res_fig["status"], "blocked")
        self.assertEqual(res_fig["l3_results"]["figure_quality"]["status"], "fail")

    def test_starter_template_passes_compliance_and_sync_metrics(self) -> None:
        import importlib.util
        tex_path = os.path.join(ROOT, "templates", "mcm", "main.tex")
        res = run("mcm_tex_compliance", {"tex_path": tex_path, "require_memo": True})
        self.assertEqual(res["status"], "pass", res)

        spec = importlib.util.spec_from_file_location(
            "sync_metrics", os.path.join(ROOT, "templates", "mcm", "sync_metrics.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        tex_macros = mod.render_numbers_tex({"model": {"rmse": 1.82}})
        self.assertIn(r"\newcommand{\MetricModelRmse}{1.82}", tex_macros)


if __name__ == "__main__":
    unittest.main()
