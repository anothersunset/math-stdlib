"""Editorial publication-grade 1:1 print-width matplotlib theme system for MCM/ICM papers (v3).

Eliminates the generic high-saturation "default AI matplotlib" look by locking each paper to ONE
of three cohesive, low-saturation academic themes inspired by Outstanding/Finalist MCM/ICM papers:

- `nordic_slate`    (Default — muted Morandi slate-blue, dusty sage, warm apricot; ideal for
                     engineering, architecture, network/OR, and general technical papers)
- `editorial_steel` (Refined steel-blue, muted coral-terracotta, soft mint, pastel regime washes;
                     ideal for multi-phase logistics, finance, and Track C/D strategic models)
- `botanical_sage`  (Deep pine-sage, soft eucalyptus, warm sandstone; ideal for Track E ecology,
                     climate, energy, and sustainability papers)

Design invariants enforced alongside `mcm.typeset.0002` and `checks.figures.figure_quality`:
- 1:1 physical print widths matched to `templates/mcm/main.tex` (US Letter, 0.9in margin -> 6.7in):
    * `FIG_WIDTH_FULL = 6.4` in
    * `FIG_WIDTH_WIDE_2PANEL = 6.5` in
    * `FIG_WIDTH_HALF = 3.1` in
- Editable TrueType vector fonts (`pdf.fonttype = 42`, `ps.fonttype = 42`)
- Harmonized academic serif/sans typography (`Liberation Serif` + STIX math to match LaTeX body)
- Thin slate spines (`0.65 pt`, `#64748B`), airy hairline grids (`#CBD5E1`), soft translucent fills
- Automatic 200-dpi Visual QA PNG previews written ONLY to `artifacts/fig_previews/`

Usage:
    from plot_style import apply_mcm_style, make_figure, get_theme, get_theme_cmap, save_vector_pdf
    apply_mcm_style(theme="nordic_slate", font_style="serif")
    fig, ax = make_figure("full")
    ...
    save_vector_pdf(fig, "figures/fig2_results.pdf")
"""
from __future__ import annotations

import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

# 1:1 physical widths (inches) matched to templates/mcm/main.tex (textwidth ~ 6.7 in)
FIG_WIDTH_FULL = 6.4
FIG_WIDTH_WIDE_2PANEL = 6.5
FIG_WIDTH_HALF = 3.1

LAYOUT_DIMS: Dict[str, Tuple[float, float]] = {
    "full": (FIG_WIDTH_FULL, 3.65),
    "two_panel": (FIG_WIDTH_WIDE_2PANEL, 3.05),
    "three_panel": (FIG_WIDTH_WIDE_2PANEL, 2.75),
    "half": (FIG_WIDTH_HALF, 2.55),
    "tall": (FIG_WIDTH_FULL, 4.45),
}

# Three cohesive low-saturation editorial academic themes (select ONE per paper!)
THEMES: Dict[str, Dict[str, Any]] = {
    "nordic_slate": {
        "name": "Nordic Slate & Warm Sand",
        "primary": "#4A6D8C",      # Muted Morandi slate-blue
        "secondary": "#8EB2C9",    # Misty ice-slate
        "accent": "#D9935A",       # Warm muted apricot-sand
        "positive": "#6E9E8B",     # Dusty sage-mint
        "warning": "#C46D5E",      # Muted terracotta-rose
        "purple": "#8E7FA8",       # Dusty lavender
        "neutral": "#5B6570",      # Refined charcoal-slate
        "ink": "#2D3748",          # Editorial dark-slate text (never harsh pure black)
        "spine": "#64748B",        # Thin slate axis border
        "grid": "#D8E0E8",         # Subtle hairline grid
        "soft_fill": "#DCE7F0",    # Airy area wash
        "light_gray": "#E5E9EE",
        "bg_bands": ["#EFF4F8", "#F8F3EB", "#EEF5F1"],
        "palette": ["#4A6D8C", "#D9935A", "#6E9E8B", "#8EB2C9", "#C46D5E", "#8E7FA8"],
        "cmap_seq_stops": ["#2B4865", "#4E7496", "#8BAAC4", "#D2DFE9", "#F7EFE2"],
        "cmap_div_stops": ["#4A6D8C", "#9FBCD2", "#F7F6F2", "#E4B288", "#C46D5E"],
    },
    "editorial_steel": {
        "name": "Editorial Steel & Terracotta",
        "primary": "#456990",      # Steel academic blue
        "secondary": "#8AA8C7",    # Soft steel mist
        "accent": "#DC7A58",       # Soft salmon-terracotta
        "positive": "#6FA38D",     # Soft seafoam-mint
        "warning": "#C89B4B",      # Muted ochre
        "purple": "#8D84A8",       # Muted iris
        "neutral": "#59626B",      # Slate gray
        "ink": "#2B3440",
        "spine": "#64748B",
        "grid": "#DCE2E8",
        "soft_fill": "#E2ECF5",
        "light_gray": "#E7EAEF",
        "bg_bands": ["#FDF4E8", "#F3F6EA", "#EDF1FA"],
        "palette": ["#456990", "#DC7A58", "#6FA38D", "#C89B4B", "#8AA8C7", "#8D84A8"],
        "cmap_seq_stops": ["#294666", "#4F789F", "#93B2CD", "#DCE6EF", "#F9EFE4"],
        "cmap_div_stops": ["#456990", "#9AB7D0", "#F7F6F2", "#EBA88E", "#C95E40"],
    },
    "botanical_sage": {
        "name": "Botanical Sage & Sandstone",
        "primary": "#3F6B5D",      # Deep pine-sage
        "secondary": "#8BB09F",    # Soft eucalyptus
        "accent": "#CC8D52",       # Warm sandstone-ochre
        "positive": "#5A849E",     # River slate-blue
        "warning": "#BE6C5B",      # Clay terracotta
        "purple": "#8C829B",       # Muted plum
        "neutral": "#59625D",      # Moss gray
        "ink": "#2B3630",
        "spine": "#62726A",
        "grid": "#D9E2DD",
        "soft_fill": "#E3EFEA",
        "light_gray": "#E6EBE8",
        "bg_bands": ["#EEF5F1", "#F8F3E8", "#ECF2F6"],
        "palette": ["#3F6B5D", "#CC8D52", "#5A849E", "#8BB09F", "#BE6C5B", "#8C829B"],
        "cmap_seq_stops": ["#244A3E", "#4A7D6C", "#91B5A5", "#D9E7E0", "#F7F0E2"],
        "cmap_div_stops": ["#3F6B5D", "#9BC0B0", "#F6F5F0", "#E0AC78", "#B85D43"],
    },
}

DEFAULT_THEME = "nordic_slate"
_ACTIVE_THEME = DEFAULT_THEME
_ACTIVE_FONT_STYLE = "serif"

# Backward-compatible palette constants (refined low-saturation defaults matching nordic_slate)
OKABE_ITO: Dict[str, str] = {
    "navy": THEMES[DEFAULT_THEME]["primary"],
    "blue": "#5E86A8",
    "sky": THEMES[DEFAULT_THEME]["secondary"],
    "teal": THEMES[DEFAULT_THEME]["positive"],
    "amber": THEMES[DEFAULT_THEME]["accent"],
    "coral": THEMES[DEFAULT_THEME]["warning"],
    "purple": THEMES[DEFAULT_THEME]["purple"],
    "slate": THEMES[DEFAULT_THEME]["neutral"],
    "light_gray": THEMES[DEFAULT_THEME]["light_gray"],
}

PALETTE: List[str] = list(THEMES[DEFAULT_THEME]["palette"])

# Perceptually uniform, colorblind- and grayscale-safe fallback colormaps (never jet/rainbow)
SEQUENTIAL_CMAP = "cividis"
DIVERGING_CMAP = "RdBu_r"


def get_theme(theme: Optional[str] = None) -> Dict[str, Any]:
    """Return the active or requested low-saturation editorial theme dictionary."""
    name = theme or _ACTIVE_THEME
    if name not in THEMES:
        raise ValueError(f"unknown theme {name!r}; expected one of {sorted(THEMES)}")
    return THEMES[name]


def get_theme_cmap(theme: Optional[str] = None, *, kind: str = "sequential", reverse: bool = False):
    """Build a bespoke perceptually smooth matplotlib LinearSegmentedColormap for the active theme."""
    from matplotlib.colors import LinearSegmentedColormap

    th = get_theme(theme)
    key = "cmap_div_stops" if kind == "diverging" else "cmap_seq_stops"
    stops = list(th[key])
    if reverse:
        stops = list(reversed(stops))
    return LinearSegmentedColormap.from_list(f"{theme or _ACTIVE_THEME}_{kind}", stops, N=256)


def apply_mcm_style(theme: Optional[str] = None, *, font_style: Optional[str] = None) -> Dict[str, Any]:
    """Apply editorial 1:1 print-scale academic styling to matplotlib global rcParams.

    Args:
        theme: One of 'nordic_slate' (default), 'editorial_steel', or 'botanical_sage'.
        font_style: 'serif' (default, matches Times/LaTeX prose) or 'sans'.
    """
    global _ACTIVE_THEME, _ACTIVE_FONT_STYLE
    import matplotlib as mpl  # lazy import so repo stays zero-dependency

    if theme is not None:
        if theme not in THEMES:
            raise ValueError(f"unknown theme {theme!r}; expected one of {sorted(THEMES)}")
        _ACTIVE_THEME = theme
    if font_style is not None:
        if font_style not in ("serif", "sans"):
            raise ValueError(f"unknown font_style {font_style!r}; expected 'serif' or 'sans'")
        _ACTIVE_FONT_STYLE = font_style

    th = THEMES[_ACTIVE_THEME]
    is_serif = _ACTIVE_FONT_STYLE == "serif"
    font_family = "serif" if is_serif else "sans-serif"

    mpl.rcParams.update({
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "font.family": font_family,
        "font.serif": ["Liberation Serif", "DejaVu Serif", "Times New Roman", "Georgia"],
        "font.sans-serif": ["Liberation Sans", "DejaVu Sans", "Arial", "Helvetica"],
        "mathtext.fontset": "stix" if is_serif else "dejavusans",
        "axes.unicode_minus": False,
        "text.color": th["ink"],
        "axes.labelcolor": th["ink"],
        "xtick.color": th["neutral"],
        "ytick.color": th["neutral"],
        "axes.edgecolor": th["spine"],
        "font.size": 9.0,
        "axes.labelsize": 9.2,
        "axes.titlesize": 9.6,
        "xtick.labelsize": 8.2,
        "ytick.labelsize": 8.2,
        "legend.fontsize": 8.0,
        "legend.frameon": False,
        "axes.linewidth": 0.65,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "xtick.major.size": 3.0,
        "ytick.major.size": 3.0,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": th["grid"],
        "grid.alpha": 0.55,
        "grid.linestyle": "--",
        "grid.linewidth": 0.48,
        "axes.axisbelow": True,
        "lines.linewidth": 1.65,
        "lines.markersize": 4.4,
        "axes.prop_cycle": mpl.cycler(color=th["palette"]),
        "figure.dpi": 150,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "figure.constrained_layout.use": True,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.05,
    })
    return th


def make_figure(
    layout: str = "full",
    *,
    nrows: int = 1,
    ncols: Optional[int] = None,
    height: Optional[float] = None,
    width: Optional[float] = None,
    theme: Optional[str] = None,
    font_style: Optional[str] = None,
    **subplots_kw: Any,
):
    """Create a 1:1 print-width editorial matplotlib figure with constrained_layout enabled.

    Args:
        layout: 'full' (6.4x3.65), 'two_panel' (6.5x3.05, default ncols=2),
                'three_panel' (6.5x2.75, default ncols=3), 'half' (3.1x2.55), or 'tall' (6.4x4.45).
        nrows: Number of subplot rows (default 1).
        ncols: Number of subplot columns (inferred from layout if omitted).
        height: Optional height override in inches.
        width: Optional width override in inches (keep <= 6.7in for LaTeX textwidth).
        theme: Optional editorial theme override ('nordic_slate'|'editorial_steel'|'botanical_sage').
        font_style: Optional font family override ('serif'|'sans').
    """
    apply_mcm_style(theme=theme, font_style=font_style)
    import matplotlib.pyplot as plt

    if layout not in LAYOUT_DIMS:
        raise ValueError(f"unknown layout {layout!r}; expected one of {sorted(LAYOUT_DIMS)}")
    default_w, default_h = LAYOUT_DIMS[layout]
    w = float(width if width is not None else default_w)
    h = float(height if height is not None else default_h)
    if ncols is None:
        if layout == "two_panel":
            ncols = 2
        elif layout == "three_panel":
            ncols = 3
        else:
            ncols = 1
    subplots_kw.setdefault("constrained_layout", True)
    return plt.subplots(nrows=nrows, ncols=ncols, figsize=(w, h), **subplots_kw)


def label_panel(ax, text: str, *, theme: Optional[str] = None) -> None:
    """Place a refined multi-panel sublabel such as '(a) Ablation Study' at top-left."""
    th = get_theme(theme)
    ax.set_title(text, loc="left", fontsize=9.3, fontweight="bold", pad=6, color=th["ink"])  # panel-label


def annotate_callout(
    ax,
    xy: Tuple[float, float],
    xytext: Tuple[float, float],
    text: str,
    *,
    color: Optional[str] = None,
    ha: str = "left",
    va: str = "center",
    rad: float = 0.14,
    fontsize: float = 7.8,
    theme: Optional[str] = None,
):
    """Add an understated editorial callout pill with fine arrow (no loud heavy borders)."""
    th = get_theme(theme)
    accent = color or th["primary"]
    return ax.annotate(
        text,
        xy=xy,
        xytext=xytext,
        ha=ha,
        va=va,
        fontsize=fontsize,
        color=th["ink"],
        bbox=dict(
            boxstyle="round,pad=0.30",
            facecolor="white",
            edgecolor=accent,
            linewidth=0.7,
            alpha=0.93,
        ),
        arrowprops=dict(
            arrowstyle="->,head_width=0.18,head_length=0.28",
            color=accent,
            lw=0.85,
            connectionstyle=f"arc3,rad={rad}",
        ),
    )


def add_kpi_card(
    ax,
    lines: Sequence[str],
    *,
    loc: str = "lower right",
    theme: Optional[str] = None,
    fontsize: float = 7.6,
):
    """Place a minimalist translucent KPI summary tag inside an open plot corner."""
    th = get_theme(theme)
    coords = {
        "upper left": (0.025, 0.96, "left", "top"),
        "upper right": (0.975, 0.96, "right", "top"),
        "lower left": (0.025, 0.04, "left", "bottom"),
        "lower right": (0.975, 0.04, "right", "bottom"),
    }
    if loc not in coords:
        raise ValueError(f"unknown loc {loc!r}; expected one of {sorted(coords)}")
    x, y, ha, va = coords[loc]
    return ax.text(
        x,
        y,
        "\n".join(lines),
        transform=ax.transAxes,
        ha=ha,
        va=va,
        fontsize=fontsize,
        color=th["ink"],
        bbox=dict(
            boxstyle="round,pad=0.32",
            facecolor="#FAFBFC",
            edgecolor=th["grid"],
            linewidth=0.75,
            alpha=0.94,
        ),
        zorder=6,
    )


def add_regime_bands(
    ax,
    bands: Sequence[Tuple[float, float, str]],
    *,
    theme: Optional[str] = None,
    label_y_frac: float = 0.965,
    fontsize: float = 7.6,
) -> None:
    """Draw soft pastel vertical regime background bands (Phase I / II / III) with inline labels."""
    th = get_theme(theme)
    washes = th["bg_bands"]
    ymin, ymax = ax.get_ylim()
    y_label = ymin + label_y_frac * (ymax - ymin)
    for idx, (x0, x1, title) in enumerate(bands):
        wash = washes[idx % len(washes)]
        ax.axvspan(x0, x1, facecolor=wash, edgecolor="none", alpha=0.82, zorder=0)
        if idx > 0:
            ax.axvline(x0, color=th["spine"], lw=0.55, ls=":", alpha=0.6, zorder=1)
        if title:
            ax.text(
                0.5 * (x0 + x1),
                y_label,
                title,
                ha="center",
                va="top",
                fontsize=fontsize,
                fontstyle="italic",
                color=th["neutral"],
                zorder=4,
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
