"""Unit tests for L3 `figure_quality` checker, 1:1 print-width chart templates,
TikZ/DOT flowchart templates, and Visual QA preview pipeline.
"""
from __future__ import annotations

import importlib.util
import json
import os
import py_compile
import sys
import tempfile
import unittest

from checks import run
from tests._schema_validator import make_validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVIDENCE_SCHEMA = os.path.join(ROOT, "specs", "contracts", "evidence.schema.json")


def _make_vector_pdf(width_in: float = 6.4, height_in: float = 3.6, *, with_font: bool = True, with_image: bool = False) -> bytes:
    """Create a minimal deterministic PDF byte payload with exact /MediaBox in points."""
    w_pt = width_in * 72.0
    h_pt = height_in * 72.0
    res_parts = []
    if with_font:
        res_parts.append(b"/Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >>")
    if with_image:
        res_parts.append(b"/XObject << /Im1 << /Type /XObject /Subtype /Image /Width 100 /Height 100 >> >>")
    resources = b"<< " + b" ".join(res_parts) + b" >>"
    body = (
        b"%PDF-1.4\n"
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n"
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n"
        + f"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 {w_pt:.2f} {h_pt:.2f}] /Resources ".encode("ascii")
        + resources
        + b" >> endobj\n%%EOF\n"
    )
    return body


CLEAN_SCRIPT_BASIC = """
from plot_style import apply_mcm_style, save_vector_pdf
import matplotlib.pyplot as plt
apply_mcm_style()
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot([1, 2, 3], [1.2, 2.4, 3.1])
ax.set_xlabel("Year")
ax.set_ylabel("Energy Demand (TWh)")
save_vector_pdf(fig, "figures/fig2_demand.pdf")
"""

CLEAN_SCRIPT_MULTIPANEL = """
import matplotlib as mpl
import matplotlib.pyplot as plt
mpl.rcParams["pdf.fonttype"] = 42
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.5, 2.9))
ax1.scatter([1, 2], [3, 4], c=[0.2, 0.8], cmap="cividis")
ax1.set_title("(a) Baseline")
ax1.set_xlabel("Cost ($M)")
ax1.set_ylabel("Risk (%)")
ax2.plot([0.0, 0.5], [1.0, 0.4])
ax2.set_title("(b) Reinforced")
ax2.set_xlabel("Removed Fraction f")
ax2.set_ylabel("LCC S(f)")
fig.savefig("figures/fig3_panels.pdf")
fig.savefig("artifacts/fig_previews/fig3_panels.png", dpi=200)
"""

CLEAN_SCRIPT_TEMPLATE_CALL = """
from charts import plot_forecast_with_intervals
plot_forecast_with_intervals([1, 2], [10, 12], [3, 4], [13, 14], [13.5, 15.0], out_path="figures/fig2.pdf")
"""

BAD_SCRIPT_BITMAP_NO_FONTTYPE = """
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot([1, 2], [3, 4])
ax.set_xlabel("X")
ax.set_ylabel("Y")
fig.savefig("figures/fig2.png")
"""

BAD_SCRIPT_TITLE_AND_JET = """
from plot_style import apply_mcm_style
import matplotlib.pyplot as plt
apply_mcm_style()
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.imshow([[1, 2], [3, 4]], cmap="jet")
ax.scatter([1, 2], [2, 3], c=[1, 2], cmap=plt.cm.rainbow)
ax.set_title("Model Performance Comparison Across Scenarios")
ax.set_xlabel("X")
ax.set_ylabel("Y")
fig.savefig("figures/fig_bad.pdf")
"""

BAD_SCRIPT_OVERSIZED_NO_LABELS = """
from plot_style import apply_mcm_style
import matplotlib.pyplot as plt
apply_mcm_style()
fig, ax = plt.subplots(figsize=(12.0, 8.0))
ax.plot([1, 2, 3], [4, 5, 6])
fig.savefig(fname="figures/fig_kw.jpg")
"""


class TestFigureQualityChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        with open(EVIDENCE_SCHEMA, encoding="utf-8") as fh:
            cls.v = make_validator(json.load(fh))

    def test_q3_matrix_q5_and_schema(self) -> None:
        pass_cases = [
            {"script_text": CLEAN_SCRIPT_BASIC},
            {"script_text": CLEAN_SCRIPT_MULTIPANEL},
            {"script_text": CLEAN_SCRIPT_TEMPLATE_CALL},
        ]
        fail_cases = [
            {"script_text": BAD_SCRIPT_BITMAP_NO_FONTTYPE},
            {"script_text": BAD_SCRIPT_TITLE_AND_JET},
            {"script_text": BAD_SCRIPT_OVERSIZED_NO_LABELS},
        ]

        for payload in pass_cases:
            res = run("figure_quality", payload, rule_id="mcm.typeset.0002")
            self.assertEqual(res["status"], "pass", f"expected pass, got: {res}")
            self.v.validate(res)

        expected_code_sets = [
            {"BITMAP_SAVEFIG", "MISSING_FONTTYPE_42"},
            {"BANNED_RAINBOW_CMAP", "DUPLICATE_INNER_TITLE"},
            {"OVERSIZED_FIGSIZE", "MISSING_AXIS_LABELS", "BITMAP_SAVEFIG"},
        ]
        for payload, exp_codes in zip(fail_cases, expected_code_sets):
            res = run("figure_quality", payload, rule_id="mcm.typeset.0002")
            self.assertEqual(res["status"], "fail", f"expected fail, got: {res}")
            got_codes = {v["code"] for v in res["evidence"]["violations"]}
            self.assertTrue(exp_codes.issubset(got_codes), f"missing {exp_codes - got_codes} in {got_codes}")
            self.v.validate(res)

        na = run("figure_quality", {}, rule_id="mcm.typeset.0002")
        self.assertEqual(na["status"], "error")
        self.assertFalse(na["evidence"]["applicability"]["applicable"])
        self.v.validate(na)

    def test_pdf_mediabox_pseudo_vector_and_latex_cross_check(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            figs = os.path.join(td, "figures")
            os.makedirs(figs)
            ok_pdf = os.path.join(figs, "fig1_framework.pdf")
            wide_pdf = os.path.join(figs, "fig_wide.pdf")
            pseudo_pdf = os.path.join(figs, "fig_raster_wrap.pdf")

            with open(ok_pdf, "wb") as fh:
                fh.write(_make_vector_pdf(6.4, 3.6, with_font=True))
            with open(wide_pdf, "wb") as fh:
                fh.write(_make_vector_pdf(12.0, 8.0, with_font=True))
            with open(pseudo_pdf, "wb") as fh:
                fh.write(_make_vector_pdf(6.4, 3.6, with_font=False, with_image=True))

            # Clean vector PDF matches LaTeX reference
            r_ok = run("figure_quality", {
                "pdf_paths": [ok_pdf],
                "tex_text": r"\includegraphics[width=0.95\linewidth]{figures/fig1_framework.pdf}",
                "check_orphans": True,
            })
            self.assertEqual(r_ok["status"], "pass", r_ok)
            self.assertAlmostEqual(r_ok["evidence"]["pdfs"][0]["width_in"], 6.4, places=2)
            self.assertAlmostEqual(r_ok["evidence"]["pdfs"][0]["height_in"], 3.6, places=2)

            # Oversized PDF caught
            r_wide = run("figure_quality", {"pdf_paths": [wide_pdf]})
            self.assertEqual(r_wide["status"], "fail")
            self.assertIn("OVERSIZED_PDF_WIDTH", {v["code"] for v in r_wide["evidence"]["violations"]})

            # Pseudo-vector raster-wrapped PDF caught unless explicitly whitelisted
            r_pseudo = run("figure_quality", {"pdf_paths": [pseudo_pdf]})
            self.assertEqual(r_pseudo["status"], "fail")
            self.assertIn("PSEUDO_VECTOR_PDF", {v["code"] for v in r_pseudo["evidence"]["violations"]})
            r_allowed = run("figure_quality", {"pdf_paths": [pseudo_pdf], "allow_raster_pdfs": ["fig_raster_wrap.pdf"]})
            self.assertEqual(r_allowed["status"], "pass", r_allowed)

            # Missing LaTeX ref + orphan PDF caught
            r_tex = run("figure_quality", {
                "pdf_paths": [ok_pdf],
                "tex_text": r"\includegraphics{figures/missing_fig.pdf}",
                "check_orphans": True,
            })
            codes = {v["code"] for v in r_tex["evidence"]["violations"]}
            self.assertIn("MISSING_REFERENCED_FIGURE", codes)
            self.assertIn("ORPHAN_FIGURE_PDF", codes)

    def test_templates_compile_and_pass_figure_quality_and_visual_qa_runner(self) -> None:
        mcm_dir = os.path.join(ROOT, "templates", "mcm")
        py_files = [
            os.path.join(mcm_dir, "plot_style.py"),
            os.path.join(mcm_dir, "charts.py"),
            os.path.join(mcm_dir, "render_fig_previews.py"),
        ]
        for path in py_files:
            py_compile.compile(path, doraise=True)

        # Our own style kit & 6 chart templates must pass figure_quality cleanly!
        res_self = run("figure_quality", {"script_paths": [py_files[0], py_files[1]]})
        self.assertEqual(res_self["status"], "pass", f"templates failed figure_quality: {res_self}")

        # Verify TikZ & DOT flowchart templates exist, fix calc/Column-4 anchoring, and align with Okabe-Ito palette
        with open(os.path.join(mcm_dir, "fig1_framework.tex"), encoding="utf-8") as fh:
            tikz_txt = fh.read()
        self.assertIn("standalone", tikz_txt)
        self.assertIn("tikzpicture", tikz_txt)
        self.assertIn("calc}", tikz_txt)
        self.assertIn("ver.east", tikz_txt)
        self.assertIn("hyphenpenalty=10000", tikz_txt)
        self.assertIn("004488", tikz_txt)

        # Verify Visual QA & v3 compound builder regression fixes in charts.py & plot_style.py
        with open(py_files[0], encoding="utf-8") as fh:
            style_txt = fh.read()
        for tname in ("nordic_slate", "editorial_steel", "botanical_sage"):
            self.assertIn(tname, style_txt)
        self.assertIn("add_kpi_card", style_txt)
        self.assertIn("add_regime_bands", style_txt)

        with open(py_files[1], encoding="utf-8") as fh:
            charts_txt = fh.read()
        self.assertIn("callout_offset", charts_txt)
        self.assertIn("label_offsets", charts_txt)
        self.assertIn("min_gap = 0.08 * y_span", charts_txt)
        self.assertIn('loc="lower right"', charts_txt)
        self.assertIn('if abs(v) < 0.005 else f"{v:+.2f}"', charts_txt)
        for fn_name in (
            "plot_regime_stacked_strategy",
            "plot_decision_heatmap",
            "plot_dual_axis_with_inset",
            "plot_schedule_and_response",
            "plot_three_panel_dashboard",
            "plot_radar_and_design_surface",
        ):
            self.assertIn(f"def {fn_name}(", charts_txt)

        # Verify v3 thumbnail-embedded blueprint & diamond-branch algorithm flow templates
        with open(os.path.join(mcm_dir, "fig1_blueprint.tex"), encoding="utf-8") as fh:
            bp_txt = fh.read()
        self.assertIn("IfFileExists", bp_txt)
        self.assertIn("4A6D8C", bp_txt)
        self.assertIn("hyphenpenalty=10000", bp_txt)

        with open(os.path.join(mcm_dir, "fig_algorithm_flow.tex"), encoding="utf-8") as fh:
            alg_txt = fh.read()
        self.assertIn("diamond", alg_txt)
        self.assertIn("4A6D8C", alg_txt)

        with open(os.path.join(mcm_dir, "fig1_framework.dot"), encoding="utf-8") as fh:
            dot_txt = fh.read()
        self.assertIn("digraph", dot_txt)
        self.assertIn("#004488", dot_txt)

        # Verify compressed FlateDecode PDF streams (like pdflatex ObjStm) still resolve MediaBox & Font
        import zlib
        compressed_inner = zlib.compress(b"/MediaBox [0 0 460.80 259.20] /Type /Font /BaseFont /Times-Roman")
        comp_pdf_bytes = b"%PDF-1.5\n1 0 obj << /Filter /FlateDecode >> stream\n" + compressed_inner + b"\nendstream endobj\n%%EOF\n"
        with tempfile.TemporaryDirectory() as td_c:
            cpath = os.path.join(td_c, "compressed_tikz.pdf")
            with open(cpath, "wb") as fh:
                fh.write(comp_pdf_bytes)
            r_comp = run("figure_quality", {"pdf_paths": [cpath]})
            self.assertEqual(r_comp["status"], "pass", r_comp)
            self.assertAlmostEqual(r_comp["evidence"]["pdfs"][0]["width_in"], 6.4, places=2)
            self.assertTrue(r_comp["evidence"]["pdfs"][0]["has_vector_font"])

        # Verify render_fig_previews.py end-to-end on a temp workspace
        spec = importlib.util.spec_from_file_location("render_fig_previews", py_files[2])
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as td:
            figs = os.path.join(td, "figures")
            prev = os.path.join(td, "artifacts", "fig_previews")
            os.makedirs(figs)
            os.makedirs(prev)
            pdf_path = os.path.join(figs, "fig1_framework.pdf")
            with open(pdf_path, "wb") as fh:
                fh.write(_make_vector_pdf(6.4, 3.6, with_font=True))
            # Pre-existing PNG preview (simulating plot_style.save_vector_pdf output)
            with open(os.path.join(prev, "fig1_framework.png"), "wb") as fh:
                fh.write(b"\x89PNG\r\n\x1a\nfake-preview")
            script_path = os.path.join(td, "make_figures.py")
            with open(script_path, "w", encoding="utf-8") as fh:
                fh.write(CLEAN_SCRIPT_BASIC)
            report_path = os.path.join(td, "artifacts", "figure_qa_report.json")

            report = mod.run_visual_qa_prep(
                figs, prev, script_paths=[script_path], report_path=report_path,
            )
            self.assertEqual(report["pdf_count"], 1)
            self.assertTrue(report["all_previews_ready"])
            self.assertEqual(report["l3_figure_quality"]["status"], "pass")
            self.assertEqual(len(report["visual_qa_checklist"]), 6)
            self.assertTrue(os.path.isfile(report_path))
            with open(report_path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            self.assertEqual(loaded["pdf_count"], 1)


if __name__ == "__main__":
    unittest.main()
