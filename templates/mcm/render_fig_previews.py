#!/usr/bin/env python3
"""Render vector PDFs to Visual QA PNG previews and run the L3 `figure_quality` audit.

Pure Python standard library at import time. Uses whichever local PDF rasterizer is
installed (`pdftoppm`, `fitz`/PyMuPDF, `pdf2image`, or `gs`), and also checks for
preview PNGs already exported by `plot_style.save_vector_pdf()`.

Usage:
    python3 render_fig_previews.py \
        --figures figures \
        --out artifacts/fig_previews \
        --scripts src/make_figures.py \
        --tex paper/main.tex \
        --report artifacts/figure_qa_report.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

VISUAL_QA_CHECKLIST: List[str] = [
    "1. Typography & Print Scale: All axis ticks, labels, and legend text remain crisp (>= 8.5 pt) at 1:1 print width with zero clipping.",
    "2. Zero Overlap: Legend, callout boxes, error bars, and tick labels never collide with data curves or panel boundaries.",
    "3. Physical Units & No Duplicate Title: Both axes display clear English labels + units; zero redundant inner plt.title() duplicating LaTeX \\caption{}.",
    "4. Palette & Print Safety: Cohesive Okabe-Ito / cividis / RdBu_r palette (zero jet/rainbow); lines remain distinguishable in grayscale.",
    "5. High-Signal Storytelling: Uncertainty bands, reference thresholds, or direct callout arrows convey quantitative takeaways at a 5-second glance.",
    "6. Single-Source Number Sync: Any annotated number inside the plot matches `artifacts/metrics.json` and `paper/numbers.tex` exactly.",
]


def _render_pdf_to_png(pdf_path: str, out_png: str, dpi: int = 200) -> Tuple[bool, str]:
    """Render first page of a vector PDF to a Visual QA PNG preview using available tools."""
    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)

    # 1. poppler pdftoppm (fastest, cleanest vector rendering)
    if shutil.which("pdftoppm"):
        prefix = os.path.splitext(out_png)[0]
        proc = subprocess.run(
            ["pdftoppm", "-png", "-r", str(dpi), "-singlefile", pdf_path, prefix],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and os.path.isfile(out_png):
            return True, "pdftoppm"

    # 2. PyMuPDF (fitz)
    try:
        import fitz  # type: ignore

        doc = fitz.open(pdf_path)
        if len(doc) > 0:
            pix = doc[0].get_pixmap(dpi=dpi)
            pix.save(out_png)
            doc.close()
            return True, "pymupdf"
    except Exception:
        pass

    # 3. Ghostscript
    gs_bin = shutil.which("gs") or shutil.which("gswin64c")
    if gs_bin:
        proc = subprocess.run(
            [
                gs_bin,
                "-dSAFER",
                "-dBATCH",
                "-dNOPAUSE",
                "-sDEVICE=png16m",
                f"-r{dpi}",
                "-dFirstPage=1",
                "-dLastPage=1",
                f"-sOutputFile={out_png}",
                pdf_path,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0 and os.path.isfile(out_png):
            return True, "ghostscript"

    # 4. Already exported directly at plot time by plot_style.save_vector_pdf()
    if os.path.isfile(out_png) and os.path.getsize(out_png) > 0:
        return True, "existing_plot_style_preview"

    return False, "no_pdf_renderer_found (install poppler/pymupdf/gs or export via plot_style.save_vector_pdf)"


def _try_run_l3_figure_quality(
    figures_dir: str,
    script_paths: List[str],
    tex_path: Optional[str],
) -> Optional[Dict[str, Any]]:
    """Run math-stdlib `checks.figures.figure_quality` if repo root is importable."""
    # Allow running either from repo root or copied inside a standalone contest workspace
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [os.getcwd(), os.path.abspath(os.path.join(here, "..", ".."))]
    for c in candidates:
        if os.path.isdir(os.path.join(c, "checks")) and c not in sys.path:
            sys.path.insert(0, c)
    try:
        from checks.figures import figure_quality
    except ImportError:
        return None

    payload: Dict[str, Any] = {"figures_dir": figures_dir}
    if script_paths:
        payload["script_paths"] = script_paths
    if tex_path and os.path.isfile(tex_path):
        payload["tex_path"] = tex_path
    return figure_quality(payload)


def run_visual_qa_prep(
    figures_dir: str,
    out_dir: str,
    *,
    dpi: int = 200,
    script_paths: Optional[List[str]] = None,
    tex_path: Optional[str] = None,
    report_path: Optional[str] = None,
) -> Dict[str, Any]:
    """Render previews for all `figures/*.pdf` and execute L3 `figure_quality` audit."""
    os.makedirs(out_dir, exist_ok=True)
    pdfs = sorted(glob.glob(os.path.join(figures_dir, "*.pdf"))) if os.path.isdir(figures_dir) else []

    previews: List[Dict[str, Any]] = []
    for pdf in pdfs:
        stem = os.path.splitext(os.path.basename(pdf))[0]
        out_png = os.path.join(out_dir, f"{stem}.png")
        ok, backend = _render_pdf_to_png(pdf, out_png, dpi=dpi)
        previews.append({
            "pdf": pdf,
            "preview_png": out_png if ok else None,
            "rendered": ok,
            "backend": backend,
        })

    l3_result = _try_run_l3_figure_quality(figures_dir, list(script_paths or []), tex_path)
    report: Dict[str, Any] = {
        "figures_dir": figures_dir,
        "preview_dir": out_dir,
        "pdf_count": len(pdfs),
        "previews": previews,
        "all_previews_ready": bool(pdfs) and all(p["rendered"] for p in previews),
        "l3_figure_quality": l3_result,
        "visual_qa_checklist": VISUAL_QA_CHECKLIST,
        "next_action": (
            "Inspect EVERY PNG in preview_dir with a multimodal image viewer against the 6-point "
            "checklist, fix any layout defects in plotting code, re-render, and only then set "
            "`visual_qa_checked: true` in CP3."
        ),
    }
    if report_path:
        parent = os.path.dirname(os.path.abspath(report_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2, ensure_ascii=False)
    return report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Render vector PDFs to Visual QA PNG previews + run L3 figure audit.")
    parser.add_argument("--figures", default="figures", help="Directory containing vector figure PDFs.")
    parser.add_argument("--out", default="artifacts/fig_previews", help="Output directory for Visual QA PNG previews.")
    parser.add_argument("--dpi", type=int, default=200, help="Preview rendering DPI (default: 200).")
    parser.add_argument("--scripts", nargs="*", default=[], help="Optional plotting script paths for AST audit.")
    parser.add_argument("--tex", default=None, help="Optional paper/main.tex path for figure reference audit.")
    parser.add_argument("--report", default="artifacts/figure_qa_report.json", help="Path to write JSON QA report.")
    args = parser.parse_args(argv)

    report = run_visual_qa_prep(
        args.figures,
        args.out,
        dpi=args.dpi,
        script_paths=args.scripts,
        tex_path=args.tex,
        report_path=args.report,
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))

    l3 = report.get("l3_figure_quality")
    if l3 is not None and l3.get("status") != "pass":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
