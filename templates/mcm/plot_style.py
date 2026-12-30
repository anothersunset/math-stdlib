"""Publication-grade 1:1 physical print-width matplotlib styling kit for MCM/ICM papers.

Enforces `mcm.typeset.0002` and `checks.figures.figure_quality`:
- 1:1 print-scale physical widths locked to `templates/mcm/main.tex`
  (US Letter 8.5in - 2 * 0.9in margin = 6.7in textwidth):
    * `FIG_WIDTH_FULL = 6.4` in (full-width single figure -> zero font shrinkage)
    * `FIG_WIDTH_WIDE_2PANEL = 6.5` in (1x2 side-by-side multi-panel figure)
    * `FIG_WIDTH_HALF = 3.1` in (half-width subfigure inside `0.48\\textwidth`)
- Editable TrueType vector fonts (`pdf.fonttype = 42`, `ps.fonttype = 42`)
- Colorblind- & grayscale-safe Okabe-Ito discrete palette + `cividis` / `RdBu_r` colormaps
- Clean academic typography (8.5–10 pt exact at 1:1 print width), no top/right spines
- Automatic 200-dpi Visual QA PNG preview saved to `artifacts/fig_previews/` (never `figures/`)

Usage:
    from plot_style import make_figure, label_panel, annotate_callout, save_vector_pdf, OKABE_ITO
    fig, ax = make_figure("full")
    ...
    save_vector_pdf(fig, "figures/fig2_results.pdf")
"""
from __future__ import annotations

import os
from typing import Any, Dict, Optional, Tuple

# 1:1 physical widths (inches) matched to templates/mcm/main.tex (textwidth ~ 6.7 in)
FIG_WIDTH_FULL = 6.4
FIG_WIDTH_WIDE_2PANEL = 6.5
FIG_WIDTH_HALF = 3.1

LAYOUT_DIMS: Dict[str, Tuple[float, float]] = {
    "full": (FIG_WIDTH_FULL, 3.6),
    "two_panel": (FIG_WIDTH_WIDE_2PANEL, 2.9),
    "half": (FIG_WIDTH_HALF, 2.5),
    "tall": (FIG_WIDTH_FULL, 4.5),
}

# Colorblind-safe Okabe-Ito palette tuned for O/F-award academic figures
OKABE_ITO: Dict[str, str] = {
    "navy": "#004488",
    "blue": "#0072B2",
    "sky": "#56B4E9",
    "teal": "#009E73",
    "amber": "#E69F00",
    "coral": "#D55E00",
    "purple": "#CC79A7",
    "slate": "#4D4D4D",
    "light_gray": "#D9D9D9",
}

PALETTE = [
    OKABE_ITO["navy"],
    OKABE_ITO["coral"],
    OKABE_ITO["teal"],
    OKABE_ITO["amber"],
    OKABE_ITO["purple"],
    OKABE_ITO["sky"],
]

# Perceptually uniform, colorblind- and grayscale-safe colormaps (never jet/rainbow)
SEQUENTIAL_CMAP = "cividis"
DIVERGING_CMAP = "RdBu_r"


def apply_mcm_style() -> None:
    """Apply publication-grade 1:1 print-scale English academic styling to matplotlib."""
    import matplotlib as mpl  # lazy import so repo stays zero-dependency

    mpl.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.unicode_minus": False,
        "font.size": 9.5,
        "axes.labelsize": 9.5,
        "axes.titlesize": 10.0,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "legend.fontsize": 8.5,
        "legend.frameon": False,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "grid.linewidth": 0.6,
        "lines.linewidth": 1.8,
        "lines.markersize": 5.0,
        "axes.prop_cycle": mpl.cycler(color=PALETTE),
        "figure.dpi": 150,
        "figure.constrained_layout.use": True,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.04,
    })


def make_figure(
    layout: str = "full",
    *,
    nrows: int = 1,
    ncols: Optional[int] = None,
    height: Optional[float] = None,
    width: Optional[float] = None,
    **subplots_kw: Any,
):
    """Create a 1:1 print-width matplotlib figure with constrained_layout enabled.

    Args:
        layout: 'full' (6.4x3.6), 'two_panel' (6.5x2.9, default ncols=2),
                'half' (3.1x2.5), or 'tall' (6.4x4.5).
        nrows: Number of subplot rows (default 1).
        ncols: Number of subplot columns (defaults to 2 for 'two_panel', else 1).
        height: Optional height override in inches.
        width: Optional width override in inches (must remain <= 6.7in for LaTeX textwidth).
    """
    apply_mcm_style()
    import matplotlib.pyplot as plt

    if layout not in LAYOUT_DIMS:
        raise ValueError(f"unknown layout {layout!r}; expected one of {sorted(LAYOUT_DIMS)}")
    default_w, default_h = LAYOUT_DIMS[layout]
    w = float(width if width is not None else default_w)
    h = float(height if height is not None else default_h)
    if ncols is None:
        ncols = 2 if layout == "two_panel" else 1
    subplots_kw.setdefault("constrained_layout", True)
    return plt.subplots(nrows=nrows, ncols=ncols, figsize=(w, h), **subplots_kw)


def label_panel(ax, text: str) -> None:
    """Place a clean multi-panel sublabel such as '(a) Ablation Study' above the top-left corner."""
    ax.set_title(text, loc="left", fontsize=9.5, fontweight="bold", pad=6, color="#1A1A1A")  # panel-label


def annotate_callout(
    ax,
    xy: Tuple[float, float],
    xytext: Tuple[float, float],
    text: str,
    *,
    color: Optional[str] = None,
    ha: str = "left",
    va: str = "center",
    rad: float = 0.15,
):
    """Add a high-signal publication callout box with curved arrow pointing to a key feature."""
    accent = color or OKABE_ITO["coral"]
    return ax.annotate(
        text,
        xy=xy,
        xytext=xytext,
        ha=ha,
        va=va,
        fontsize=8.3,
        fontweight="medium",
        color="#1A1A1A",
        bbox=dict(
            boxstyle="round,pad=0.28",
            facecolor="white",
            edgecolor=accent,
            linewidth=0.9,
            alpha=0.94,
        ),
        arrowprops=dict(
            arrowstyle="->,head_width=0.22,head_length=0.32",
            color=accent,
            lw=1.1,
            connectionstyle=f"arc3,rad={rad}",
        ),
    )


def save_vector_pdf(
    fig,
    path: str,
    *,
    preview_dir: Optional[str] = "artifacts/fig_previews",
    preview_dpi: int = 200,
) -> str:
    """Save figure strictly as editable vector PDF and optionally write a Visual QA PNG preview.

    Preview PNGs are written ONLY to `preview_dir` (never `figures/`) so LaTeX only includes
    vector PDFs while the multimodal Agent / team can visually inspect rendered pixels.
    """
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".pdf", ".eps", ".svg"):
        raise ValueError(f"MCM figures must be vector (.pdf/.eps/.svg), got {path!r}")
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    fig.savefig(path, format=ext.lstrip("."), bbox_inches="tight")

    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        stem = os.path.splitext(os.path.basename(path))[0]
        preview_path = os.path.join(preview_dir, f"{stem}.png")
        fig.savefig(preview_path, format="png", dpi=preview_dpi, bbox_inches="tight")  # preview-only
    return path
