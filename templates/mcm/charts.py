"""Six publication-grade, 1:1 print-width MCM/ICM figure builders for Tracks C, D, and E.

Every builder:
- Uses `plot_style.make_figure` (exact 6.4 in / 6.5 in LaTeX print width -> zero font shrinkage)
- Enforces colorblind-safe Okabe-Ito colors + `cividis` / `RdBu_r` colormaps
- Adds high-signal visual storytelling (uncertainty bands, knee-point callouts, panel labels,
  direct labels, threshold lines) without duplicate in-plot titles
- Lazy-imports matplotlib/numpy so importing or linting stays zero-dependency
- Exports editable vector PDF to `figures/*.pdf` AND Visual QA PNG preview to `artifacts/fig_previews/`

Track mapping:
1. `plot_forecast_with_intervals` — Track C: History + Baseline vs Enhanced + 80%/95% PI bands
2. `plot_ablation_and_shap`       — Track C: 1x2 multi-panel (a) Ablation bars + (b) SHAP lollipop
3. `plot_pareto_frontier`         — Track D: Dominated cloud + Pareto front + Knee Point callout
4. `plot_network_resilience`      — Track D: 1x2 (a) Centrality topology + (b) Attack percolation + AUC
5. `plot_policy_scenarios`        — Track E: Multi-scenario trajectories + CI fan + target line + edge labels
6. `plot_tornado_sensitivity`     — C/D/E universal: Diverging tornado sensitivity + swing % + stability note
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from plot_style import (
    OKABE_ITO,
    PALETTE,
    SEQUENTIAL_CMAP,
    annotate_callout,
    label_panel,
    make_figure,
    save_vector_pdf,
)


def plot_forecast_with_intervals(
    t_hist: Sequence[float],
    y_hist: Sequence[float],
    t_future: Sequence[float],
    y_base: Sequence[float],
    y_enh: Sequence[float],
    *,
    y_true_future: Optional[Sequence[float]] = None,
    pi80: Optional[Tuple[Sequence[float], Sequence[float]]] = None,
    pi95: Optional[Tuple[Sequence[float], Sequence[float]]] = None,
    xlabel: str = "Time Period",
    ylabel: str = "Target Outcome (units)",
    split_label: str = "Holdout Split",
    callout: Optional[Tuple[float, float, float, float, str]] = None,
    out_path: str = "figures/fig_forecast_intervals.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track C: Observed history + Baseline vs Enhanced forecast + calibrated 80%/95% PI bands."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full")
    ax.plot(t_hist, y_hist, color=OKABE_ITO["slate"], lw=1.7, label="Observed (Train)")
    if y_true_future is not None:
        ax.plot(t_future, y_true_future, color="#1A1A1A", lw=1.5, ls=":", marker="o", ms=3.5, label="Observed (Holdout)")

    if pi95 is not None:
        ax.fill_between(t_future, pi95[0], pi95[1], color=OKABE_ITO["sky"], alpha=0.22, label="95% Conformal PI")
    if pi80 is not None:
        ax.fill_between(t_future, pi80[0], pi80[1], color=OKABE_ITO["blue"], alpha=0.26, label="80% Conformal PI")

    ax.plot(t_future, y_base, color=OKABE_ITO["amber"], lw=1.7, ls="--", label="Model I (Baseline)")
    ax.plot(t_future, y_enh, color=OKABE_ITO["navy"], lw=2.1, label="Model II (Enhanced)")

    if len(t_future) > 0:
        split_x = t_future[0]
        ax.axvline(split_x, color=OKABE_ITO["slate"], lw=1.0, ls="-.")
        ymin, ymax = ax.get_ylim()
        ax.text(split_x, ymax - 0.04 * (ymax - ymin), f" {split_label}", fontsize=8.0, color=OKABE_ITO["slate"], va="top")

    if callout is not None:
        x_pt, y_pt, x_txt, y_txt, text = callout
        annotate_callout(ax, (x_pt, y_pt), (x_txt, y_txt), text, color=OKABE_ITO["navy"])

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="best", ncol=2)
    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_ablation_and_shap(
    variant_names: Sequence[str],
    variant_scores: Sequence[float],
    *,
    variant_stds: Optional[Sequence[float]] = None,
    feature_names: Sequence[str],
    shap_values: Sequence[float],
    ablation_xlabel: str = "Holdout RMSE (lower is better)",
    shap_xlabel: str = "Signed Mean SHAP Impact",
    lower_is_better: bool = True,
    out_path: str = "figures/fig_ablation_shap.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track C: 1x2 multi-panel (a) Ablation bars with error bars + (b) Signed SHAP lollipop."""
    import matplotlib.pyplot as plt

    fig, (ax_a, ax_b) = make_figure("two_panel", ncols=2, height=3.0)

    # Panel (a): Model Ablation
    y_pos = list(range(len(variant_names)))
    best_idx = (
        min(range(len(variant_scores)), key=lambda i: variant_scores[i])
        if lower_is_better
        else max(range(len(variant_scores)), key=lambda i: variant_scores[i])
    )
    bar_colors = [OKABE_ITO["navy"] if i == best_idx else OKABE_ITO["sky"] for i in y_pos]
    xerr = list(variant_stds) if variant_stds is not None else None
    ax_a.barh(y_pos, variant_scores, xerr=xerr, color=bar_colors, height=0.58, capsize=2.5, ecolor=OKABE_ITO["slate"])
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(variant_names)
    ax_a.invert_yaxis()
    max_s = max(variant_scores) if variant_scores else 1.0
    for idx, val in enumerate(variant_scores):
        pad = (variant_stds[idx] if variant_stds is not None else 0.0) + 0.02 * max_s
        ax_a.text(val + pad, idx, f"{val:.3g}", va="center", fontsize=8.0, color="#1A1A1A")
    ax_a.set_xlim(0, max_s * 1.22)
    ax_a.set_xlabel(ablation_xlabel)
    ax_a.set_ylabel("Model Variant")
    label_panel(ax_a, "(a) Component Ablation")

    # Panel (b): Signed SHAP / Feature Importance Lollipop
    paired = sorted(zip(feature_names, shap_values), key=lambda kv: abs(kv[1]), reverse=True)
    f_names = [kv[0] for kv in paired]
    f_vals = [kv[1] for kv in paired]
    fy = list(range(len(f_names)))
    ax_b.axvline(0.0, color=OKABE_ITO["slate"], lw=0.9)
    for idx, val in enumerate(f_vals):
        col = OKABE_ITO["coral"] if val >= 0 else OKABE_ITO["teal"]
        ax_b.hlines(idx, 0.0, val, color=col, lw=2.0)
        ax_b.scatter([val], [idx], color=col, s=36, zorder=3)
    ax_b.set_yticks(fy)
    ax_b.set_yticklabels(f_names)
    ax_b.invert_yaxis()
    ax_b.set_xlabel(shap_xlabel)
    ax_b.set_ylabel("Predictor")
    label_panel(ax_b, "(b) Feature Attribution (SHAP)")

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_pareto_frontier(
    pareto_x: Sequence[float],
    pareto_y: Sequence[float],
    *,
    dominated_x: Optional[Sequence[float]] = None,
    dominated_y: Optional[Sequence[float]] = None,
    knee_index: Optional[int] = None,
    knee_text: Optional[str] = None,
    xlabel: str = "Objective 1: Total Cost ($M)",
    ylabel: str = "Objective 2: Unmet Demand / Risk (%)",
    out_path: str = "figures/fig_pareto_frontier.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track D: Multi-objective Pareto frontier with dominated cloud, anchors, and Knee Point callout."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full")
    if dominated_x is not None and dominated_y is not None:
        ax.scatter(
            dominated_x,
            dominated_y,
            color=OKABE_ITO["light_gray"],
            edgecolors=OKABE_ITO["slate"],
            linewidths=0.4,
            s=22,
            alpha=0.7,
            label="Feasible Dominated Solutions",
        )

    order = sorted(range(len(pareto_x)), key=lambda i: pareto_x[i])
    px = [pareto_x[i] for i in order]
    py = [pareto_y[i] for i in order]
    ax.plot(px, py, color=OKABE_ITO["navy"], lw=2.0, label="Pareto-Optimal Frontier")
    ax.scatter(px, py, color=OKABE_ITO["blue"], s=36, zorder=3)

    if len(px) >= 2:
        ax.scatter([px[0], px[-1]], [py[0], py[-1]], color=OKABE_ITO["teal"], marker="s", s=52, zorder=4, label="Anchor Extremes")

    if len(px) > 0:
        if knee_index is None:
            # Normalized distance to utopia corner (min x, min y)
            xmin, xmax = min(px), max(px)
            ymin, ymax = min(py), max(py)
            dx = (xmax - xmin) or 1.0
            dy = (ymax - ymin) or 1.0
            k_idx = min(range(len(px)), key=lambda i: ((px[i] - xmin) / dx) ** 2 + ((py[i] - ymin) / dy) ** 2)
        else:
            k_idx = order.index(knee_index) if knee_index in order else 0
        kx, ky = px[k_idx], py[k_idx]
        ax.scatter([kx], [ky], color=OKABE_ITO["coral"], marker="*", s=155, zorder=5, label="Recommended Knee Point")
        xspan = (max(px) - min(px)) or 1.0
        yspan = (max(py) - min(py)) or 1.0
        note = knee_text or f"Knee Point\n({kx:.3g}, {ky:.3g})"
        annotate_callout(ax, (kx, ky), (kx + 0.18 * xspan, ky + 0.18 * yspan), note, color=OKABE_ITO["coral"])

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper right")
    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_network_resilience(
    node_positions: Dict[str, Tuple[float, float]],
    edges: Sequence[Tuple[str, str]],
    node_centrality: Dict[str, float],
    f_removed: Sequence[float],
    lcc_random: Sequence[float],
    lcc_targeted_base: Sequence[float],
    lcc_targeted_reinforced: Sequence[float],
    *,
    lcc_random_band: Optional[Tuple[Sequence[float], Sequence[float]]] = None,
    critical_nodes: Optional[Iterable[str]] = None,
    fc_threshold: Optional[float] = None,
    auc_gain_text: Optional[str] = None,
    out_path: str = "figures/fig_network_resilience.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track D: 1x2 multi-panel (a) Centrality-scaled network topology + (b) Percolation attack curves."""
    import matplotlib.pyplot as plt

    fig, (ax_a, ax_b) = make_figure("two_panel", ncols=2, height=3.0)

    # Panel (a): Topology map (zero dependency on networkx)
    for u, v in edges:
        if u in node_positions and v in node_positions:
            x0, y0 = node_positions[u]
            x1, y1 = node_positions[v]
            ax_a.plot([x0, x1], [y0, y1], color="#BFBFBF", lw=0.75, zorder=1)

    nodes = list(node_positions.keys())
    xs = [node_positions[n][0] for n in nodes]
    ys = [node_positions[n][1] for n in nodes]
    scores = [float(node_centrality.get(n, 0.0)) for n in nodes]
    s_max = max(scores) if scores and max(scores) > 0 else 1.0
    sizes = [32.0 + 135.0 * (s / s_max) for s in scores]
    crit_set = set(critical_nodes or [])

    sc = ax_a.scatter(xs, ys, c=scores, cmap=SEQUENTIAL_CMAP, s=sizes, edgecolors="#222222", linewidths=0.5, zorder=2)
    if crit_set:
        cxs = [node_positions[n][0] for n in nodes if n in crit_set]
        cys = [node_positions[n][1] for n in nodes if n in crit_set]
        csizes = [sizes[i] * 1.15 for i, n in enumerate(nodes) if n in crit_set]
        ax_a.scatter(cxs, cys, facecolors="none", edgecolors=OKABE_ITO["coral"], linewidths=1.6, s=csizes, zorder=3)
    cbar = fig.colorbar(sc, ax=ax_a, fraction=0.045, pad=0.02)
    cbar.set_label("Centrality", fontsize=8.0)
    cbar.ax.tick_params(labelsize=7.5)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_visible(False)
    ax_a.grid(False)
    label_panel(ax_a, "(a) Critical Hub Topology")

    # Panel (b): Percolation / Cascading Failure Curves
    if lcc_random_band is not None:
        ax_b.fill_between(f_removed, lcc_random_band[0], lcc_random_band[1], color=OKABE_ITO["sky"], alpha=0.22)
    ax_b.plot(f_removed, lcc_random, color=OKABE_ITO["teal"], lw=1.6, ls=":", label="Random Failure")
    ax_b.plot(f_removed, lcc_targeted_base, color=OKABE_ITO["coral"], lw=1.8, ls="--", label="Targeted (Baseline)")
    ax_b.plot(f_removed, lcc_targeted_reinforced, color=OKABE_ITO["navy"], lw=2.1, label="Targeted (Reinforced)")
    ax_b.fill_between(
        f_removed,
        lcc_targeted_base,
        lcc_targeted_reinforced,
        color=OKABE_ITO["navy"],
        alpha=0.12,
        label="Resilience Gain",
    )

    if fc_threshold is not None:
        ax_b.axvline(fc_threshold, color=OKABE_ITO["coral"], lw=1.0, ls="-.")
        ax_b.text(fc_threshold + 0.015, 0.94, f"$f_c={fc_threshold:.2f}$", fontsize=8.0, color=OKABE_ITO["coral"], va="top")

    if auc_gain_text and len(f_removed) >= 3:
        mid = len(f_removed) // 2
        ymid = 0.5 * (lcc_targeted_base[mid] + lcc_targeted_reinforced[mid])
        annotate_callout(
            ax_b,
            (f_removed[mid], ymid),
            (min(f_removed[-1] * 0.55, f_removed[mid] + 0.12), min(0.82, ymid + 0.18)),
            auc_gain_text,
            color=OKABE_ITO["navy"],
        )

    ax_b.set_xlabel("Fraction of Removed Nodes $f$")
    ax_b.set_ylabel("Largest Connected Component $S(f)$")
    ax_b.set_ylim(-0.02, 1.04)
    ax_b.legend(loc="lower left", fontsize=7.8)
    label_panel(ax_b, "(b) Attack Percolation & Gain")

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_policy_scenarios(
    years: Sequence[float],
    scenarios: Dict[str, Sequence[float]],
    *,
    recommended_name: Optional[str] = None,
    recommended_band: Optional[Tuple[Sequence[float], Sequence[float]]] = None,
    target_level: Optional[float] = None,
    target_label: str = "Sustainability Target",
    xlabel: str = "Projection Year",
    ylabel: str = "Composite Sustainability Index",
    out_path: str = "figures/fig_policy_scenarios.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track E: Multi-scenario trajectories with uncertainty band, target threshold, and direct right-edge labels."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full")
    line_styles = ["-", "--", "-.", ":"]
    names = list(scenarios.keys())

    if recommended_band is not None:
        ax.fill_between(years, recommended_band[0], recommended_band[1], color=OKABE_ITO["sky"], alpha=0.22, label="90% Scenario Band")

    for idx, name in enumerate(names):
        vals = scenarios[name]
        is_rec = recommended_name is not None and name == recommended_name
        color = OKABE_ITO["navy"] if is_rec else PALETTE[(idx + 1) % len(PALETTE)]
        lw = 2.4 if is_rec else 1.6
        ls = "-" if is_rec else line_styles[(idx + 1) % len(line_styles)]
        ax.plot(years, vals, color=color, lw=lw, ls=ls, label=name)
        if len(years) > 0 and len(vals) > 0:
            ax.text(
                years[-1] + 0.015 * ((years[-1] - years[0]) or 1.0),
                vals[-1],
                name,
                color=color,
                fontsize=8.2,
                fontweight="bold" if is_rec else "normal",
                va="center",
            )

    if target_level is not None:
        ax.axhline(target_level, color=OKABE_ITO["teal"], lw=1.2, ls=":")
        ax.text(years[0], target_level, f" {target_label} ({target_level:.3g})", color=OKABE_ITO["teal"], fontsize=8.0, va="bottom")

    if len(years) >= 2:
        span = years[-1] - years[0]
        ax.set_xlim(years[0], years[-1] + 0.24 * span)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper left", ncol=2, fontsize=8.0)
    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_tornado_sensitivity(
    param_names: Sequence[str],
    low_deltas: Sequence[float],
    high_deltas: Sequence[float],
    *,
    baseline_value: float = 0.0,
    xlabel: str = "Change in Objective vs. Baseline (%)",
    stability_note: Optional[str] = None,
    out_path: str = "figures/fig_tornado_sensitivity.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Universal C/D/E: Sorted diverging tornado chart quantifying +/- parameter swing around baseline."""
    import matplotlib.pyplot as plt

    rows = sorted(
        zip(param_names, low_deltas, high_deltas),
        key=lambda r: abs(r[2] - r[1]),
        reverse=True,
    )
    names = [r[0] for r in rows]
    lows = [r[1] - baseline_value for r in rows]
    highs = [r[2] - baseline_value for r in rows]

    fig, ax = make_figure("full", height=max(2.9, 0.45 * len(names) + 1.1))
    y_pos = list(range(len(names)))
    ax.axvline(0.0, color="#1A1A1A", lw=1.0)
    ax.barh(y_pos, lows, color=OKABE_ITO["blue"], height=0.56, label="Low Perturbation (-20%)")
    ax.barh(y_pos, highs, color=OKABE_ITO["coral"], height=0.56, label="High Perturbation (+20%)")

    max_abs = max([abs(v) for v in lows + highs] or [1.0])
    for idx, (lo, hi) in enumerate(zip(lows, highs)):
        ax.text(lo - 0.02 * max_abs, idx, f"{lo:+.1f}", va="center", ha="right", fontsize=8.0, color=OKABE_ITO["blue"])
        ax.text(hi + 0.02 * max_abs, idx, f"{hi:+.1f}", va="center", ha="left", fontsize=8.0, color=OKABE_ITO["coral"])

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlim(-max_abs * 1.28, max_abs * 1.28)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Perturbed Parameter")
    ax.legend(loc="lower right")

    if stability_note:
        ax.text(
            0.02,
            0.06,
            stability_note,
            transform=ax.transAxes,
            fontsize=8.2,
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", edgecolor=OKABE_ITO["navy"], alpha=0.92),
        )

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved
