"""Publication-grade English matplotlib styling helper for MCM/ICM papers.

Enforces `mcm.typeset.0002`:
- Vector PDF output with editable TrueType fonts (`pdf.fonttype = 42`)
- Colorblind-safe Okabe-Ito academic palette
- Clean typography (>= 9pt at print width), removed top/right spines, subtle grid
- No duplicate inner figure title (use LaTeX `\\caption{}` instead)

Usage inside your plotting scripts:
    from plot_style import apply_mcm_style, OKABE_ITO, save_vector_pdf
    apply_mcm_style()
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    ...
    save_vector_pdf(fig, "figures/fig2_results.pdf")
"""
from __future__ import annotations

import os
from typing import Dict

# Colorblind-safe Okabe-Ito palette tuned for academic vector figures
OKABE_ITO: Dict[str, str] = {
    "navy": "#004488",
    "blue": "#0072B2",
    "sky": "#56B4E9",
    "teal": "#009E73",
    "amber": "#E69F00",
    "coral": "#D55E00",
    "purple": "#CC79A7",
    "slate": "#4D4D4D",
}

PALETTE = [
    OKABE_ITO["navy"],
    OKABE_ITO["coral"],
    OKABE_ITO["teal"],
    OKABE_ITO["amber"],
    OKABE_ITO["purple"],
    OKABE_ITO["sky"],
]


def apply_mcm_style() -> None:
    """Apply clean English academic styling to matplotlib global rcParams."""
    import matplotlib as mpl  # lazy import so repo stays zero-dependency

    mpl.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
        "axes.unicode_minus": False,
        "font.size": 10,
        "axes.labelsize": 10.5,
        "axes.titlesize": 11,
        "xtick.labelsize": 9.5,
        "ytick.labelsize": 9.5,
        "legend.fontsize": 9.5,
        "legend.frameon": False,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
        "axes.prop_cycle": mpl.cycler(color=PALETTE),
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.05,
    })


def save_vector_pdf(fig, path: str) -> str:
    """Save figure strictly as editable vector PDF (rejecting bitmap extensions)."""
    ext = os.path.splitext(path)[1].lower()
    if ext not in (".pdf", ".eps", ".svg"):
        raise ValueError(f"MCM figures must be vector (.pdf/.eps/.svg), got {path!r}")
    parent = os.path.dirname(os.path.abspath(path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    fig.savefig(path, format=ext.lstrip("."), bbox_inches="tight")
    return path
