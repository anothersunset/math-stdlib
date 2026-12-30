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

    fig, ax = make_figure("full", height=3.85)
    ax.plot(t_hist, y_hist, color=OKABE_ITO["slate"], lw=1.7, label="Observed (Train)")
    if y_true_future is not None:
        ax.plot(t_future, y_true_future, color="#1A1A1A", lw=1.5, ls=":", marker="o", ms=3.5, label="Observed (Holdout)")

    if pi95 is not None:
        ax.fill_between(t_future, pi95[0], pi95[1], color=OKABE_ITO["sky"], alpha=0.22, label="95% Conformal PI")
    if pi80 is not None:
        ax.fill_between(t_future, pi80[0], pi80[1], color=OKABE_ITO["blue"], alpha=0.26, label="80% Conformal PI")

    ax.plot(t_future, y_base, color=OKABE_ITO["amber"], lw=1.7, ls="--", label="Model I (Baseline)")
    ax.plot(t_future, y_enh, color=OKABE_ITO["navy"], lw=2.1, label="Model II (Enhanced)")

    ymin, ymax = ax.get_ylim()
    y_span = (ymax - ymin) or 1.0
    ax.set_ylim(ymin - 0.04 * y_span, ymax + 0.14 * y_span)
    ymin, ymax = ax.get_ylim()

    if len(t_future) > 0:
        split_x = t_future[0]
        ax.axvline(split_x, color=OKABE_ITO["slate"], lw=1.0, ls="-.")
        ax.text(split_x + 0.04, ymin + 0.025 * (ymax - ymin), split_label, fontsize=7.6, color=OKABE_ITO["slate"], va="bottom", ha="left")

    if callout is not None:
        x_pt, y_pt, x_txt, y_txt, text = callout
        annotate_callout(ax, (x_pt, y_pt), (x_txt, y_txt), text, color=OKABE_ITO["navy"], ha="left", va="bottom")

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    # Place compact horizontal legend above plot area so it NEVER collides with curves or callouts
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        fontsize=7.6,
        columnspacing=1.1,
        handlelength=1.8,
        frameon=False,
    )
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

    fig, (ax_a, ax_b) = make_figure("two_panel", width=6.4, ncols=2, height=3.05)

    # Panel (a): Model Ablation (omit redundant y-axis label to preserve 1:1 print width)
    y_pos = list(range(len(variant_names)))
    best_idx = (
        min(range(len(variant_scores)), key=lambda i: variant_scores[i])
        if lower_is_better
        else max(range(len(variant_scores)), key=lambda i: variant_scores[i])
    )
    bar_colors = [OKABE_ITO["navy"] if i == best_idx else OKABE_ITO["sky"] for i in y_pos]
    xerr = list(variant_stds) if variant_stds is not None else None
    ax_a.barh(y_pos, variant_scores, xerr=xerr, color=bar_colors, height=0.56, capsize=2.5, ecolor=OKABE_ITO["slate"])
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(variant_names, fontsize=8.0)
    ax_a.invert_yaxis()
    max_s_err = max(
        (v + (variant_stds[i] if variant_stds is not None else 0.0) for i, v in enumerate(variant_scores)),
        default=1.0,
    )
    if max_s_err <= 0:
        max_s_err = 1.0
    for idx, val in enumerate(variant_scores):
        pad = (variant_stds[idx] if variant_stds is not None else 0.0) + 0.025 * max_s_err
        ax_a.text(val + pad, idx, f"{val:.3g}", va="center", ha="left", fontsize=7.5, color="#1A1A1A")
    ax_a.set_xlim(0, max_s_err * 1.24)
    ax_a.set_xlabel(ablation_xlabel, fontsize=8.4)
    label_panel(ax_a, "(a) Component Ablation")

    # Panel (b): Signed SHAP / Feature Importance Lollipop
    paired = sorted(zip(feature_names, shap_values), key=lambda kv: abs(kv[1]), reverse=True)
    f_names = [kv[0] for kv in paired]
    f_vals = [kv[1] for kv in paired]
    fy = list(range(len(f_names)))
    max_abs = max((abs(v) for v in f_vals), default=1.0) or 1.0
    ax_b.axvline(0.0, color=OKABE_ITO["slate"], lw=0.9)
    for idx, val in enumerate(f_vals):
        col = OKABE_ITO["coral"] if val >= 0 else OKABE_ITO["teal"]
        ax_b.hlines(idx, 0.0, val, color=col, lw=2.0)
        ax_b.scatter([val], [idx], color=col, s=34, zorder=3)
        offset = 0.05 * max_abs
        ax_b.text(
            val + (offset if val >= 0 else -offset),
            idx,
            f"{val:+.2f}",
            va="center",
            ha="left" if val >= 0 else "right",
            fontsize=7.3,
            color=col,
        )
    ax_b.scatter([], [], color=OKABE_ITO["coral"], s=24, label="+ increases")
    ax_b.scatter([], [], color=OKABE_ITO["teal"], s=24, label="- reduces")
    ax_b.set_xlim(-max_abs * 1.38, max_abs * 1.38)
    ax_b.set_yticks(fy)
    ax_b.set_yticklabels(f_names, fontsize=7.8)
    ax_b.invert_yaxis()
    ax_b.set_ylim(len(f_names) - 0.15, -0.55)
    ax_b.set_xlabel(shap_xlabel, fontsize=8.4)
    ax_b.legend(
        loc="lower right",
        bbox_to_anchor=(1.0, 0.01),
        ncol=1,
        fontsize=6.9,
        handletextpad=0.2,
        borderaxespad=0.2,
        frameon=True,
        facecolor="white",
        edgecolor="none",
        framealpha=0.92,
    )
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
    callout_offset: Tuple[float, float] = (-0.28, -0.26),
    callout_ha: str = "center",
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
        annotate_callout(
            ax,
            (kx, ky),
            (kx + callout_offset[0] * xspan, ky + callout_offset[1] * yspan),
            note,
            color=OKABE_ITO["coral"],
            ha=callout_ha,
        )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper right", fontsize=8.0)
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
    critical_labels: Optional[Dict[str, str]] = None,
    label_offsets: Optional[Dict[str, Tuple[float, float, str, str]]] = None,
    fc_threshold: Optional[float] = None,
    auc_gain_text: Optional[str] = None,
    legend_loc: str = "upper right",
    out_path: str = "figures/fig_network_resilience.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track D: 1x2 multi-panel (a) Centrality-scaled network topology + (b) Percolation attack curves."""
    import matplotlib.pyplot as plt

    fig, (ax_a, ax_b) = make_figure("two_panel", ncols=2, height=3.15)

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
    sizes = [30.0 + 125.0 * (s / s_max) for s in scores]
    crit_set = set(critical_nodes or [])

    sc = ax_a.scatter(xs, ys, c=scores, cmap=SEQUENTIAL_CMAP, s=sizes, edgecolors="#222222", linewidths=0.5, zorder=2)
    if crit_set:
        cxs = [node_positions[n][0] for n in nodes if n in crit_set]
        cys = [node_positions[n][1] for n in nodes if n in crit_set]
        csizes = [sizes[i] * 1.18 for i, n in enumerate(nodes) if n in crit_set]
        ax_a.scatter(cxs, cys, facecolors="none", edgecolors=OKABE_ITO["coral"], linewidths=1.5, s=csizes, zorder=3)

    if critical_labels:
        x_span = (max(xs) - min(xs)) if xs else 1.0
        y_span = (max(ys) - min(ys)) if ys else 1.0
        cy_mid = (max(ys) + min(ys)) / 2.0 if ys else 0.0
        cx_mid = (max(xs) + min(xs)) / 2.0 if xs else 0.0
        for nid, lbl in critical_labels.items():
            if nid not in node_positions:
                continue
            nx_pt, ny_pt = node_positions[nid]
            if label_offsets and nid in label_offsets:
                dx_f, dy_f, ha, va = label_offsets[nid]
            else:
                dx_f = -0.05 if nx_pt < cx_mid else 0.05
                dy_f = 0.09 if ny_pt >= cy_mid else -0.09
                ha = "right" if dx_f < 0 else "left"
                va = "bottom" if dy_f > 0 else "top"
            ax_a.text(
                nx_pt + dx_f * x_span,
                ny_pt + dy_f * y_span,
                lbl,
                fontsize=6.5,
                fontweight="bold",
                color=OKABE_ITO["coral"],
                ha=ha,
                va=va,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.9),
                zorder=4,
            )

    ax_a.set_aspect("equal", adjustable="datalim")
    ax_a.margins(0.14)
    cbar = fig.colorbar(sc, ax=ax_a, fraction=0.045, pad=0.02)
    cbar.set_label("Centrality", fontsize=8.0)
    cbar.ax.tick_params(labelsize=7.2)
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
        # Place threshold label cleanly at bottom-right of vertical line to stay far from upper legend
        ax_b.text(
            fc_threshold + 0.015,
            0.03,
            f"$f_c={fc_threshold:.2f}$",
            fontsize=7.6,
            color=OKABE_ITO["coral"],
            va="bottom",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85),
        )

    if auc_gain_text and len(f_removed) >= 3:
        # Anchor arrow at the widest gap, place callout box in open bottom-left whitespace
        mid = max(
            range(len(f_removed)),
            key=lambda i: abs(lcc_targeted_reinforced[i] - lcc_targeted_base[i]),
        )
        ymid = 0.5 * (lcc_targeted_base[mid] + lcc_targeted_reinforced[mid])
        f_max = f_removed[-1] or 1.0
        annotate_callout(
            ax_b,
            (f_removed[mid], ymid),
            (f_removed[0] + 0.01 * f_max, 0.22),
            auc_gain_text,
            color=OKABE_ITO["navy"],
            ha="left",
            va="center",
            rad=-0.12,
        )

    ax_b.set_xlabel("Fraction of Removed Nodes $f$", fontsize=8.4)
    ax_b.set_ylabel("Largest Connected Component $S(f)$", fontsize=8.4)
    ax_b.set_ylim(-0.02, 1.04)
    ax_b.legend(loc=legend_loc, fontsize=6.9, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9)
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
    """Track E: Multi-scenario trajectories with uncertainty band, target threshold, and de-collided edge labels."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full")
    line_styles = ["-", "--", "-.", ":"]
    names = list(scenarios.keys())

    if recommended_band is not None:
        ax.fill_between(years, recommended_band[0], recommended_band[1], color=OKABE_ITO["sky"], alpha=0.22, label="90% Scenario Band")

    end_items: List[Tuple[str, float, str, bool]] = []
    for idx, name in enumerate(names):
        vals = scenarios[name]
        is_rec = recommended_name is not None and name == recommended_name
        color = OKABE_ITO["navy"] if is_rec else PALETTE[(idx + 1) % len(PALETTE)]
        lw = 2.4 if is_rec else 1.6
        ls = "-" if is_rec else line_styles[(idx + 1) % len(line_styles)]
        ax.plot(years, vals, color=color, lw=lw, ls=ls)
        if len(years) > 0 and len(vals) > 0:
            end_items.append((name, float(vals[-1]), color, is_rec))

    if target_level is not None:
        ax.axhline(target_level, color=OKABE_ITO["teal"], lw=1.2, ls=":")
        # Place target label on the open right side above the dashed line so rising curves never cross it
        ax.text(
            years[-1] - 0.02 * ((years[-1] - years[0]) or 1.0),
            target_level,
            f"{target_label} ({target_level:.3g})",
            color=OKABE_ITO["teal"],
            fontsize=7.9,
            va="bottom",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
        )

    # Compute y-range including all trajectories & optional uncertainty band before spacing right-edge labels
    ax.relim()
    ax.autoscale_view()
    ymin, ymax = ax.get_ylim()
    y_span = (ymax - ymin) or 1.0
    min_gap = 0.08 * y_span

    if end_items and len(years) >= 2:
        span = (years[-1] - years[0]) or 1.0
        end_items.sort(key=lambda item: item[1])
        placed_y = [item[1] for item in end_items]
        for i in range(1, len(placed_y)):
            if placed_y[i] - placed_y[i - 1] < min_gap:
                placed_y[i] = placed_y[i - 1] + min_gap
        if placed_y[-1] > ymax - 0.04 * y_span:
            shift = placed_y[-1] - (ymax - 0.04 * y_span)
            placed_y = [y - shift for y in placed_y]
        if placed_y[0] < ymin + 0.04 * y_span:
            ax.set_ylim(placed_y[0] - 0.06 * y_span, ymax)

        x_end = years[-1]
        x_label = x_end + 0.032 * span
        for (name, raw_y, color, is_rec), py in zip(end_items, placed_y):
            if abs(py - raw_y) > 0.012 * y_span:
                ax.plot([x_end, x_label - 0.008 * span], [raw_y, py], color=color, lw=0.75, alpha=0.75)
            ax.text(
                x_label,
                py,
                name,
                color=color,
                fontsize=8.0,
                fontweight="bold" if is_rec else "normal",
                va="center",
                ha="left",
            )
        ax.set_xlim(years[0], years[-1] + 0.30 * span)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if recommended_band is not None:
        ax.legend(loc="upper left", fontsize=8.0)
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
    legend_loc: str = "lower right",
    note_pos: Tuple[float, float] = (0.02, 0.06),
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

    fig, ax = make_figure("full", height=max(3.0, 0.48 * len(names) + 1.25))
    y_pos = list(range(len(names)))
    ax.axvline(0.0, color="#1A1A1A", lw=1.0)
    ax.barh(y_pos, lows, color=OKABE_ITO["blue"], height=0.56, label="Low Perturbation (-20%)")
    ax.barh(y_pos, highs, color=OKABE_ITO["coral"], height=0.56, label="High Perturbation (+20%)")

    max_abs = max([abs(v) for v in lows + highs] or [1.0]) or 1.0
    fmt = (lambda v: "0.00" if abs(v) < 0.005 else f"{v:+.2f}") if max_abs < 3.0 else (lambda v: "0.0" if abs(v) < 0.05 else f"{v:+.1f}")
    for idx, (lo, hi) in enumerate(zip(lows, highs)):
        ax.text(
            lo - 0.025 * max_abs if lo < 0 else lo + 0.025 * max_abs,
            idx,
            fmt(lo),
            va="center",
            ha="right" if lo < 0 else "left",
            fontsize=7.9,
            color=OKABE_ITO["blue"],
        )
        ax.text(
            hi - 0.025 * max_abs if hi < 0 else hi + 0.025 * max_abs,
            idx,
            fmt(hi),
            va="center",
            ha="right" if hi < 0 else "left",
            fontsize=7.9,
            color=OKABE_ITO["coral"],
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlim(-max_abs * 1.32, max_abs * 1.32)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Perturbed Parameter")
    ax.legend(loc=legend_loc, fontsize=7.9)

    if stability_note:
        ax.text(
            note_pos[0],
            note_pos[1],
            stability_note,
            transform=ax.transAxes,
            fontsize=7.9,
            va="bottom",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white", edgecolor=OKABE_ITO["navy"], alpha=0.92),
        )

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved
