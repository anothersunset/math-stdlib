"""Editorial O/F-award MCM/ICM figure builders for Tracks C, D, and E (v3).

Includes:
- 6 upgraded core builders (automatically harmonized with the active low-saturation editorial theme):
  1. `plot_forecast_with_intervals`
  2. `plot_ablation_and_shap`
  3. `plot_pareto_frontier`
  4. `plot_network_resilience`
  5. `plot_policy_scenarios`
  6. `plot_tornado_sensitivity`
- 6 signature context-coupled compound builders (modeled on top O-award visual grammar):
  7. `plot_regime_stacked_strategy`   — Stacked strategy bars + optional demand envelope + Phase I/II/III pastel bands
  8. `plot_decision_heatmap`          — Theme-gradient heatmap + cell values + bold solver-selected cell outlines
  9. `plot_dual_axis_with_inset`      — Dual-axis soft-filled curve + embedded zoomed inset subplot + corner KPI card
 10. `plot_schedule_and_response`     — Coupled top 24h categorical Gantt control strip + bottom dual-axis response
 11. `plot_three_panel_dashboard`     — Synchronized 1x3 entity strip: Cause -> Optimization/Constraint -> Before/After
 12. `plot_radar_and_design_surface`  — 1x2 multi-scenario Radar + theme-gradient 2D design-space contour/heatmap

All builders lazy-import matplotlib/numpy so the repository remains zero-dependency at import time,
enforce 1:1 physical print width (<= 6.5 in), and pass `checks.figures.figure_quality` with 0 violations.
"""
from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from plot_style import (
    add_kpi_card,
    add_regime_bands,
    annotate_callout,
    get_theme,
    get_theme_cmap,
    label_panel,
    make_figure,
    save_vector_pdf,
)


# ============================================================================
# Part 1: Upgraded Core Builders (harmonized with v3 low-saturation themes)
# ============================================================================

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
    theme: Optional[str] = None,
    out_path: str = "figures/fig_forecast_intervals.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track C: Observed history + Baseline vs Enhanced forecast + calibrated 80%/95% PI bands."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full", height=3.8, theme=theme)
    th = get_theme(theme)
    ax.plot(t_hist, y_hist, color=th["neutral"], lw=1.45, label="Observed (Train)")
    if y_true_future is not None:
        ax.plot(t_future, y_true_future, color=th["ink"], lw=1.35, ls=":", marker="o", ms=3.2, label="Observed (Holdout)")

    if pi95 is not None:
        ax.fill_between(t_future, pi95[0], pi95[1], color=th["secondary"], alpha=0.22, label="95% Conformal PI")
    if pi80 is not None:
        ax.fill_between(t_future, pi80[0], pi80[1], color=th["primary"], alpha=0.18, label="80% Conformal PI")

    ax.plot(t_future, y_base, color=th["accent"], lw=1.55, ls="--", label="Model I (Baseline)")
    ax.plot(t_future, y_enh, color=th["primary"], lw=1.95, label="Model II (Enhanced)")

    ymin, ymax = ax.get_ylim()
    y_span = (ymax - ymin) or 1.0
    ax.set_ylim(ymin - 0.04 * y_span, ymax + 0.14 * y_span)
    ymin, ymax = ax.get_ylim()

    if len(t_future) > 0:
        split_x = t_future[0]
        ax.axvline(split_x, color=th["spine"], lw=0.85, ls="-.")
        ax.text(split_x + 0.04, ymin + 0.025 * (ymax - ymin), split_label, fontsize=7.5, color=th["neutral"], va="bottom", ha="left")

    if callout is not None:
        x_pt, y_pt, x_txt, y_txt, text = callout
        annotate_callout(ax, (x_pt, y_pt), (x_txt, y_txt), text, color=th["primary"], ha="left", va="bottom", theme=theme)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=3,
        fontsize=7.5,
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
    theme: Optional[str] = None,
    out_path: str = "figures/fig_ablation_shap.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track C: 1x2 multi-panel (a) Ablation bars with error bars + (b) Signed SHAP lollipop."""
    import matplotlib.pyplot as plt

    fig, (ax_a, ax_b) = make_figure("two_panel", width=6.4, ncols=2, height=3.05, theme=theme)
    th = get_theme(theme)

    y_pos = list(range(len(variant_names)))
    best_idx = (
        min(range(len(variant_scores)), key=lambda i: variant_scores[i])
        if lower_is_better
        else max(range(len(variant_scores)), key=lambda i: variant_scores[i])
    )
    bar_colors = [th["primary"] if i == best_idx else th["secondary"] for i in y_pos]
    xerr = list(variant_stds) if variant_stds is not None else None
    ax_a.barh(
        y_pos,
        variant_scores,
        xerr=xerr,
        color=bar_colors,
        alpha=0.90,
        height=0.55,
        capsize=2.2,
        ecolor=th["neutral"],
        error_kw={"lw": 0.9},
    )
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(variant_names, fontsize=8.0)
    ax_a.invert_yaxis()
    max_s_err = max(
        (v + (variant_stds[i] if variant_stds is not None else 0.0) for i, v in enumerate(variant_scores)),
        default=1.0,
    ) or 1.0
    for idx, val in enumerate(variant_scores):
        pad = (variant_stds[idx] if variant_stds is not None else 0.0) + 0.025 * max_s_err
        ax_a.text(val + pad, idx, f"{val:.3g}", va="center", ha="left", fontsize=7.5, color=th["ink"])
    ax_a.set_xlim(0, max_s_err * 1.24)
    ax_a.set_xlabel(ablation_xlabel, fontsize=8.3)
    label_panel(ax_a, "(a) Component Ablation", theme=theme)

    paired = sorted(zip(feature_names, shap_values), key=lambda kv: abs(kv[1]), reverse=True)
    f_names = [kv[0] for kv in paired]
    f_vals = [kv[1] for kv in paired]
    fy = list(range(len(f_names)))
    max_abs = max((abs(v) for v in f_vals), default=1.0) or 1.0
    ax_b.axvline(0.0, color=th["spine"], lw=0.8)
    for idx, val in enumerate(f_vals):
        col = th["warning"] if val >= 0 else th["positive"]
        ax_b.hlines(idx, 0.0, val, color=col, lw=1.7)
        ax_b.scatter([val], [idx], color=col, s=32, zorder=3)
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
    ax_b.scatter([], [], color=th["warning"], s=22, label="+ increases")
    ax_b.scatter([], [], color=th["positive"], s=22, label="- reduces")
    ax_b.set_xlim(-max_abs * 1.38, max_abs * 1.38)
    ax_b.set_yticks(fy)
    ax_b.set_yticklabels(f_names, fontsize=7.8)
    ax_b.invert_yaxis()
    ax_b.set_ylim(len(f_names) - 0.15, -0.55)
    ax_b.set_xlabel(shap_xlabel, fontsize=8.3)
    ax_b.legend(
        loc="lower right",
        bbox_to_anchor=(1.0, 0.01),
        ncol=1,
        fontsize=7.0,
        handletextpad=0.2,
        borderaxespad=0.2,
        frameon=True,
        facecolor="white",
        edgecolor="none",
        framealpha=0.92,
    )
    label_panel(ax_b, "(b) Feature Attribution (SHAP)", theme=theme)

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
    theme: Optional[str] = None,
    out_path: str = "figures/fig_pareto_frontier.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track D: Multi-objective Pareto frontier with dominated cloud, anchors, and Knee Point callout."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full", theme=theme)
    th = get_theme(theme)
    if dominated_x is not None and dominated_y is not None:
        ax.scatter(
            dominated_x,
            dominated_y,
            color=th["light_gray"],
            edgecolors=th["spine"],
            linewidths=0.35,
            s=20,
            alpha=0.72,
            label="Feasible Dominated Solutions",
        )

    order = sorted(range(len(pareto_x)), key=lambda i: pareto_x[i])
    px = [pareto_x[i] for i in order]
    py = [pareto_y[i] for i in order]
    ax.plot(px, py, color=th["primary"], lw=1.75, label="Pareto-Optimal Frontier")
    ax.scatter(px, py, color=th["secondary"], edgecolors=th["primary"], linewidths=0.7, s=32, zorder=3)

    if len(px) >= 2:
        ax.scatter([px[0], px[-1]], [py[0], py[-1]], color=th["positive"], marker="s", s=46, zorder=4, label="Anchor Extremes")

    if len(px) > 0:
        if knee_index is None:
            xmin, xmax = min(px), max(px)
            ymin, ymax = min(py), max(py)
            dx = (xmax - xmin) or 1.0
            dy = (ymax - ymin) or 1.0
            k_idx = min(range(len(px)), key=lambda i: ((px[i] - xmin) / dx) ** 2 + ((py[i] - ymin) / dy) ** 2)
        else:
            k_idx = order.index(knee_index) if knee_index in order else 0
        kx, ky = px[k_idx], py[k_idx]
        ax.scatter([kx], [ky], color=th["warning"], marker="*", s=140, zorder=5, label="Recommended Knee Point")
        xspan = (max(px) - min(px)) or 1.0
        yspan = (max(py) - min(py)) or 1.0
        note = knee_text or f"Knee Point\n({kx:.3g}, {ky:.3g})"
        annotate_callout(
            ax,
            (kx, ky),
            (kx + callout_offset[0] * xspan, ky + callout_offset[1] * yspan),
            note,
            color=th["warning"],
            ha=callout_ha,
            theme=theme,
        )

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(loc="upper right", fontsize=7.9)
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
    reinforced_edges: Optional[Sequence[Tuple[str, str]]] = None,
    reinforced_label: str = "Reinforced Links",
    water_polygons: Optional[Sequence[Sequence[Tuple[float, float]]]] = None,
    water_label: Optional[str] = None,
    fc_threshold: Optional[float] = None,
    auc_gain_text: Optional[str] = None,
    legend_loc: str = "upper right",
    theme: Optional[str] = None,
    out_path: str = "figures/fig_network_resilience.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track D: 1x2 (a) Spatial/Geographic hub topology + (b) Percolation attack curves."""
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch, Polygon

    fig, (ax_a, ax_b) = make_figure("two_panel", ncols=2, height=3.25, theme=theme)
    th = get_theme(theme)
    cmap = get_theme_cmap(theme, kind="sequential", reverse=True)

    # Optional stylized geographic water / river basin backdrop (breaks generic floating-dot look)
    if water_polygons:
        for poly in water_polygons:
            ax_a.add_patch(
                Polygon(
                    poly,
                    closed=True,
                    facecolor=th["soft_fill"],
                    edgecolor=th["secondary"],
                    linewidth=0.65,
                    alpha=0.82,
                    zorder=0,
                )
            )

    for u, v in edges:
        if u in node_positions and v in node_positions:
            x0, y0 = node_positions[u]
            x1, y1 = node_positions[v]
            ax_a.plot([x0, x1], [y0, y1], color="#B8C2CC", lw=0.75, zorder=1)

    if reinforced_edges:
        for u, v in reinforced_edges:
            if u in node_positions and v in node_positions:
                x0, y0 = node_positions[u]
                x1, y1 = node_positions[v]
                ax_a.plot([x0, x1], [y0, y1], color=th["positive"], lw=1.45, ls="--", zorder=2)

    nodes = list(node_positions.keys())
    xs = [node_positions[n][0] for n in nodes]
    ys = [node_positions[n][1] for n in nodes]
    scores = [float(node_centrality.get(n, 0.0)) for n in nodes]
    s_max = max(scores) if scores and max(scores) > 0 else 1.0
    sizes = [28.0 + 118.0 * (s / s_max) for s in scores]
    crit_set = set(critical_nodes or [])

    sc = ax_a.scatter(xs, ys, c=scores, cmap=cmap, s=sizes, edgecolors=th["ink"], linewidths=0.45, zorder=3)
    if crit_set:
        cxs = [node_positions[n][0] for n in nodes if n in crit_set]
        cys = [node_positions[n][1] for n in nodes if n in crit_set]
        csizes = [sizes[i] * 1.24 for i, n in enumerate(nodes) if n in crit_set]
        ax_a.scatter(cxs, cys, facecolors="none", edgecolors=th["warning"], linewidths=1.4, s=csizes, zorder=4)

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
                fontsize=6.7,
                fontweight="bold",
                color=th["warning"],
                ha=ha,
                va=va,
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
                zorder=5,
            )

    ax_a.set_aspect("equal", adjustable="datalim")
    ax_a.margins(0.10)
    cbar = fig.colorbar(sc, ax=ax_a, fraction=0.044, pad=0.02)
    cbar.set_label("Betweenness Centrality", fontsize=7.6)
    cbar.ax.tick_params(labelsize=7.0)
    cbar.outline.set_linewidth(0.5)
    ax_a.set_xticks([])
    ax_a.set_yticks([])
    for sp in ax_a.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(th["grid"])
        sp.set_linewidth(0.6)
    ax_a.grid(False)

    map_handles = []
    if water_polygons and water_label:
        map_handles.append(Patch(facecolor=th["soft_fill"], edgecolor=th["secondary"], linewidth=0.65, label=water_label))
    if reinforced_edges:
        map_handles.append(Line2D([0], [0], color=th["positive"], lw=1.45, ls="--", label=reinforced_label))
    if crit_set:
        map_handles.append(
            Line2D(
                [0],
                [0],
                marker="o",
                linestyle="none",
                markerfacecolor="none",
                markeredgecolor=th["warning"],
                markeredgewidth=1.3,
                markersize=5.2,
                label="Critical Hub",
            )
        )
    if map_handles:
        ax_a.legend(
            handles=map_handles,
            loc="upper center",
            bbox_to_anchor=(0.5, -0.025),
            ncol=len(map_handles),
            fontsize=6.5,
            handlelength=1.4,
            handletextpad=0.35,
            columnspacing=0.8,
            frameon=False,
        )
    label_panel(ax_a, "(a) Harbor Corridor Topology", theme=theme)

    # Panel (b): Percolation curves
    if lcc_random_band is not None:
        ax_b.fill_between(f_removed, lcc_random_band[0], lcc_random_band[1], color=th["secondary"], alpha=0.22)
    ax_b.plot(f_removed, lcc_random, color=th["positive"], lw=1.45, ls=":", label="Random Failure")
    ax_b.plot(f_removed, lcc_targeted_base, color=th["warning"], lw=1.55, ls="--", label="Targeted (Baseline)")
    ax_b.plot(f_removed, lcc_targeted_reinforced, color=th["primary"], lw=1.9, label="Targeted (Reinforced)")
    ax_b.fill_between(
        f_removed,
        lcc_targeted_base,
        lcc_targeted_reinforced,
        color=th["primary"],
        alpha=0.13,
        label="Resilience Gain",
    )

    if fc_threshold is not None:
        ax_b.axvline(fc_threshold, color=th["warning"], lw=0.85, ls="-.")
        ax_b.text(
            fc_threshold + 0.015,
            0.03,
            f"$f_c={fc_threshold:.2f}$",
            fontsize=7.5,
            color=th["warning"],
            va="bottom",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.86),
        )

    f_max = f_removed[-1] if f_removed else 1.0
    ax_b.set_xlim(-0.025, f_max + 0.02)

    if auc_gain_text and len(f_removed) >= 3:
        mid = max(
            range(len(f_removed)),
            key=lambda i: abs(lcc_targeted_reinforced[i] - lcc_targeted_base[i]),
        )
        ymid = 0.5 * (lcc_targeted_base[mid] + lcc_targeted_reinforced[mid])
        x_txt = -0.012 if (fc_threshold is not None and fc_threshold < 0.22) else f_removed[0] + 0.01 * f_max
        annotate_callout(
            ax_b,
            (f_removed[mid], ymid),
            (x_txt, 0.22),
            auc_gain_text,
            color=th["primary"],
            ha="left",
            va="center",
            rad=-0.12,
            fontsize=6.7,
            theme=theme,
        )

    ax_b.set_xlabel("Fraction of Removed Nodes $f$", fontsize=8.3)
    ax_b.set_ylabel("Largest Connected Component $S(f)$", fontsize=8.3)
    ax_b.set_ylim(-0.02, 1.04)
    ax_b.legend(loc=legend_loc, fontsize=6.9, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9)
    label_panel(ax_b, "(b) Attack Percolation & Gain", theme=theme)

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
    theme: Optional[str] = None,
    out_path: str = "figures/fig_policy_scenarios.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Track E: Multi-scenario trajectories with uncertainty band, target threshold, and de-collided edge labels."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full", theme=theme)
    th = get_theme(theme)
    pal = th["palette"]
    line_styles = ["-", "--", "-.", ":"]
    names = list(scenarios.keys())

    if recommended_band is not None:
        ax.fill_between(years, recommended_band[0], recommended_band[1], color=th["secondary"], alpha=0.24, label="90% Scenario Band")

    end_items: List[Tuple[str, float, str, bool]] = []
    for idx, name in enumerate(names):
        vals = scenarios[name]
        is_rec = recommended_name is not None and name == recommended_name
        color = th["primary"] if is_rec else pal[(idx + 1) % len(pal)]
        lw = 2.1 if is_rec else 1.45
        ls = "-" if is_rec else line_styles[(idx + 1) % len(line_styles)]
        ax.plot(years, vals, color=color, lw=lw, ls=ls)
        if len(years) > 0 and len(vals) > 0:
            end_items.append((name, float(vals[-1]), color, is_rec))

    if target_level is not None:
        ax.axhline(target_level, color=th["positive"], lw=1.05, ls=":")
        ax.text(
            years[-1] - 0.02 * ((years[-1] - years[0]) or 1.0),
            target_level,
            f"{target_label} ({target_level:.3g})",
            color=th["positive"],
            fontsize=7.8,
            va="bottom",
            ha="right",
            bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
        )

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
                ax.plot([x_end, x_label - 0.008 * span], [raw_y, py], color=color, lw=0.7, alpha=0.75)
            ax.text(
                x_label,
                py,
                name,
                color=color,
                fontsize=7.9,
                fontweight="bold" if is_rec else "normal",
                va="center",
                ha="left",
            )
        ax.set_xlim(years[0], years[-1] + 0.30 * span)

    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if recommended_band is not None:
        ax.legend(loc="upper left", fontsize=7.9)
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
    theme: Optional[str] = None,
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

    fig, ax = make_figure("full", height=max(3.0, 0.48 * len(names) + 1.25), theme=theme)
    th = get_theme(theme)
    y_pos = list(range(len(names)))
    ax.axvline(0.0, color=th["ink"], lw=0.85)
    ax.barh(y_pos, lows, color=th["primary"], alpha=0.88, height=0.56, label="Low Perturbation (-20%)")
    ax.barh(y_pos, highs, color=th["accent"], alpha=0.88, height=0.56, label="High Perturbation (+20%)")

    max_abs = max([abs(v) for v in lows + highs] or [1.0]) or 1.0
    fmt = (lambda v: "0.00" if abs(v) < 0.005 else f"{v:+.2f}") if max_abs < 3.0 else (lambda v: "0.0" if abs(v) < 0.05 else f"{v:+.1f}")
    for idx, (lo, hi) in enumerate(zip(lows, highs)):
        ax.text(
            lo - 0.025 * max_abs if lo < 0 else lo + 0.025 * max_abs,
            idx,
            fmt(lo),
            va="center",
            ha="right" if lo < 0 else "left",
            fontsize=7.8,
            color=th["primary"],
        )
        ax.text(
            hi - 0.025 * max_abs if hi < 0 else hi + 0.025 * max_abs,
            idx,
            fmt(hi),
            va="center",
            ha="right" if hi < 0 else "left",
            fontsize=7.8,
            color=th["accent"],
        )

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names)
    ax.invert_yaxis()
    ax.set_xlim(-max_abs * 1.32, max_abs * 1.32)
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Perturbed Parameter")
    ax.legend(loc=legend_loc, fontsize=7.8)

    if stability_note:
        ax.text(
            note_pos[0],
            note_pos[1],
            stability_note,
            transform=ax.transAxes,
            fontsize=7.7,
            va="bottom",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.28", facecolor="#FAFBFC", edgecolor=th["grid"], lw=0.75, alpha=0.94),
        )

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


# ============================================================================
# Part 2: Signature Context-Coupled Compound Editorial Builders (v3)
# ============================================================================

def plot_regime_stacked_strategy(
    x_labels: Sequence[str],
    series: Dict[str, Sequence[float]],
    *,
    envelope: Optional[Tuple[str, Sequence[float]]] = None,
    regimes: Optional[Sequence[Tuple[float, float, str]]] = None,
    xlabel: str = "Planning Period",
    ylabel: str = "Allocated Capacity / Volume",
    kpi_lines: Optional[Sequence[str]] = None,
    theme: Optional[str] = None,
    out_path: str = "figures/fig_regime_strategy.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Stacked strategy bars + dashed demand/target envelope + Phase I/II/III pastel regime washes."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full", height=3.65, theme=theme)
    th = get_theme(theme)
    pal = [th["primary"], th["accent"], th["positive"], th["secondary"], th["purple"]]

    xs = list(range(len(x_labels)))
    bottom = [0.0] * len(xs)
    bar_w = 0.72
    for idx, (name, vals) in enumerate(series.items()):
        col = pal[idx % len(pal)]
        ax.bar(
            xs,
            vals,
            bottom=bottom,
            width=bar_w,
            color=col,
            alpha=0.88,
            edgecolor="white",
            linewidth=0.6,
            label=name,
            zorder=2,
        )
        bottom = [b + float(v) for b, v in zip(bottom, vals)]

    if envelope is not None:
        env_name, env_vals = envelope
        ax.plot(
            xs,
            env_vals,
            color=th["warning"],
            lw=1.7,
            ls="--",
            marker="o",
            ms=3.6,
            label=env_name,
            zorder=4,
        )

    top_val = max(bottom + (list(envelope[1]) if envelope is not None else [0.0]), default=1.0)
    ax.set_ylim(0.0, top_val * 1.20)
    ax.set_xlim(-0.55, len(xs) - 0.45)

    if regimes:
        add_regime_bands(ax, regimes, theme=theme, label_y_frac=0.965, fontsize=7.6)

    if kpi_lines:
        add_kpi_card(ax, kpi_lines, loc="lower right", theme=theme)

    ax.set_xticks(xs)
    ax.set_xticklabels(x_labels, fontsize=7.8)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.legend(
        loc="lower center",
        bbox_to_anchor=(0.5, 1.01),
        ncol=min(4, len(series) + (1 if envelope else 0)),
        fontsize=7.6,
        frameon=False,
    )
    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_decision_heatmap(
    matrix: Sequence[Sequence[float]],
    row_labels: Sequence[str],
    col_labels: Sequence[str],
    *,
    selected_cells: Optional[Iterable[Tuple[int, int]]] = None,
    selection_label: str = "MILP Selected",
    cbar_label: str = "Risk / Cost Multiplier",
    xlabel: str = "Month",
    ylabel: str = "Corridor / Site",
    value_fmt: str = "{:.2f}",
    reverse_cmap: bool = True,
    theme: Optional[str] = None,
    out_path: str = "figures/fig_decision_heatmap.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Theme-gradient annotated heatmap with bold solver selection rectangles (MILP/schedule overlay)."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch, Rectangle

    n_rows = len(matrix)
    n_cols = len(matrix[0]) if n_rows else 0
    fig, ax = make_figure("full", height=max(3.15, 0.34 * n_rows + 1.15), theme=theme)
    th = get_theme(theme)
    cmap = get_theme_cmap(theme, kind="sequential", reverse=reverse_cmap)

    flat = [float(v) for row in matrix for v in row]
    vmin = min(flat) if flat else 0.0
    vmax = max(flat) if flat else 1.0
    vmid = 0.5 * (vmin + vmax)

    im = ax.imshow(matrix, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
    for r in range(n_rows):
        for c in range(n_cols):
            val = float(matrix[r][c])
            # Choose crisp readable ink based on background luminance
            dark_cell = (val >= vmid) if reverse_cmap else (val <= vmid)
            txt_col = "white" if dark_cell else th["ink"]
            ax.text(c, r, value_fmt.format(val), ha="center", va="center", fontsize=6.9, color=txt_col)

    # Subtle white cell separators
    for x in range(n_cols + 1):
        ax.axvline(x - 0.5, color="white", lw=0.6, zorder=2)
    for y in range(n_rows + 1):
        ax.axhline(y - 0.5, color="white", lw=0.6, zorder=2)

    sel_list = list(selected_cells or [])
    for r, c in sel_list:
        ax.add_patch(
            Rectangle(
                (c - 0.48, r - 0.48),
                0.96,
                0.96,
                fill=False,
                edgecolor=th["warning"],
                linewidth=1.55,
                zorder=4,
            )
        )

    cbar = fig.colorbar(im, ax=ax, fraction=0.036, pad=0.02)
    cbar.set_label(cbar_label, fontsize=8.0)
    cbar.ax.tick_params(labelsize=7.4)
    cbar.outline.set_linewidth(0.55)

    ax.set_xticks(list(range(n_cols)))
    ax.set_xticklabels(col_labels, fontsize=7.8)
    ax.set_yticks(list(range(n_rows)))
    ax.set_yticklabels(row_labels, fontsize=7.9)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(th["spine"])
        sp.set_linewidth(0.6)

    if sel_list:
        handle = Patch(facecolor="none", edgecolor=th["warning"], linewidth=1.55, label=selection_label)
        ax.legend(handles=[handle], loc="lower right", bbox_to_anchor=(1.0, 1.01), frameon=False, fontsize=7.8)

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_dual_axis_with_inset(
    x: Sequence[float],
    y_left: Sequence[float],
    y_right: Sequence[float],
    *,
    left_label: str = "Primary Metric",
    right_label: str = "Secondary Metric",
    left_band: Optional[Tuple[Sequence[float], Sequence[float]]] = None,
    y_left_obs: Optional[Tuple[Sequence[float], Sequence[float], str]] = None,
    inset_xrange: Optional[Tuple[float, float]] = None,
    inset_bounds: Tuple[float, float, float, float] = (0.07, 0.56, 0.37, 0.38),
    inset_label: str = "Zoomed Shock Window",
    kpi_lines: Optional[Sequence[str]] = None,
    kpi_loc: str = "lower left",
    xlabel: str = "Time",
    ylabel_left: str = "Primary Axis (units)",
    ylabel_right: str = "Secondary Axis (units)",
    theme: Optional[str] = None,
    out_path: str = "figures/fig_dual_inset.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Dual-axis editorial curve with soft translucent area wash, embedded Inset Zoom, and KPI card."""
    import matplotlib.pyplot as plt

    fig, ax = make_figure("full", height=3.85, theme=theme)
    th = get_theme(theme)

    # Soft translucent area wash under primary curve (signature 2604153 Fig 8 look)
    left_all_lo = list(y_left) + (list(left_band[0]) if left_band is not None else [])
    left_all_hi = list(y_left) + (list(left_band[1]) if left_band is not None else [])
    if y_left_obs is not None:
        left_all_lo.extend(list(y_left_obs[1]))
        left_all_hi.extend(list(y_left_obs[1]))
    l_min, l_max = min(left_all_lo), max(left_all_hi)
    l_span = (l_max - l_min) or 1.0
    lower_kpi = bool(kpi_lines and kpi_loc.startswith("lower"))
    y_floor = l_min - (0.30 if lower_kpi else 0.12) * l_span

    ax.fill_between(x, y_floor, y_left, color=th["soft_fill"], alpha=0.52, zorder=1)
    if left_band is not None:
        ax.fill_between(x, left_band[0], left_band[1], color=th["secondary"], alpha=0.28, label="95% Conformal PI", zorder=2)

    l1, = ax.plot(x, y_left, color=th["primary"], lw=1.85, label=left_label, zorder=3)
    handles = [l1]
    if y_left_obs is not None:
        ox, oy, olabel = y_left_obs
        l_obs, = ax.plot(ox, oy, color=th["ink"], lw=1.1, ls=":", marker="o", ms=2.8, alpha=0.85, label=olabel, zorder=4)
        handles.append(l_obs)

    ax.set_ylim(y_floor, l_max + 0.06 * l_span)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel_left, color=th["primary"])
    ax.tick_params(axis="y", colors=th["primary"])

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(True)
    ax2.spines["right"].set_edgecolor(th["accent"])
    ax2.spines["right"].set_linewidth(0.65)
    ax2.grid(False)
    l2, = ax2.plot(x, y_right, color=th["accent"], lw=1.45, ls="--", label=right_label, zorder=3)
    r_min, r_max = min(y_right), max(y_right)
    r_span = (r_max - r_min) or 1.0
    ax2.set_ylim(r_min - (0.34 if lower_kpi else 0.08) * r_span, r_max + 0.06 * r_span)
    ax2.set_ylabel(ylabel_right, color=th["accent"])
    ax2.tick_params(axis="y", colors=th["accent"])
    handles.append(l2)

    # Embedded Inset Zoom subplot on foreground twin axis so secondary curves never cross it
    if inset_xrange is not None:
        x0, x1 = inset_xrange
        axins = ax2.inset_axes(list(inset_bounds))
        axins.set_facecolor("white")
        mask = [i for i, xv in enumerate(x) if x0 <= xv <= x1]
        if mask:
            ix = [x[i] for i in mask]
            iy = [y_left[i] for i in mask]
            i_vals = list(iy)
            if left_band is not None:
                i_vals.extend([left_band[0][i] for i in mask])
                i_vals.extend([left_band[1][i] for i in mask])
            om = []
            if y_left_obs is not None:
                ox, oy, _ = y_left_obs
                om = [(px, py) for px, py in zip(ox, oy) if x0 <= px <= x1]
                i_vals.extend([p[1] for p in om])
            i_min, i_max = min(i_vals), max(i_vals)
            i_span = (i_max - i_min) or 1.0
            i_floor = i_min - 0.06 * i_span
            axins.fill_between(ix, i_floor, iy, color=th["soft_fill"], alpha=0.55)
            if left_band is not None:
                axins.fill_between(ix, [left_band[0][i] for i in mask], [left_band[1][i] for i in mask], color=th["secondary"], alpha=0.30)
            axins.plot(ix, iy, color=th["primary"], lw=1.45)
            if om:
                axins.plot([p[0] for p in om], [p[1] for p in om], color=th["ink"], lw=0.9, ls=":", marker="o", ms=2.4)
            axins.set_xlim(x0, x1)
            axins.set_ylim(i_floor, i_max + 0.22 * i_span)
            axins.tick_params(labelsize=6.6, length=2.2)
            axins.grid(True, color=th["grid"], lw=0.4, ls="--", alpha=0.5)
            for sp in axins.spines.values():
                sp.set_visible(True)
                sp.set_edgecolor(th["spine"])
                sp.set_linewidth(0.65)
            axins.text(
                0.5,
                0.96,
                inset_label,
                transform=axins.transAxes,
                ha="center",
                va="top",
                fontsize=6.9,
                fontweight="bold",
                color=th["ink"],
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.88),
            )
            ax.axvspan(x0, x1, color=th["soft_fill"], alpha=0.22, zorder=0)

    if kpi_lines:
        add_kpi_card(ax2, kpi_lines, loc=kpi_loc, theme=theme, fontsize=7.4)

    labels = [h.get_label() for h in handles]
    if left_band is not None:
        from matplotlib.patches import Patch
        handles.append(Patch(facecolor=th["secondary"], alpha=0.35, label="95% Conformal PI"))
        labels.append("95% Conformal PI")
    ax.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 1.01), ncol=min(4, len(handles)), fontsize=7.5, frameon=False)

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_schedule_and_response(
    hours: Sequence[float],
    schedule_segments: Sequence[Tuple[float, float, str]],
    mode_colors: Dict[str, str],
    y_left_series: Dict[str, Sequence[float]],
    y_right_series: Dict[str, Sequence[float]],
    *,
    xlabel: str = "Hour of Day",
    ylabel_left: str = "Queue / Load",
    ylabel_right: str = "Speed / Efficiency",
    top_panel_label: str = "(a) Adaptive Control Schedule",
    bottom_panel_label: str = "(b) Coupled Physical Response",
    theme: Optional[str] = None,
    out_path: str = "figures/fig_schedule_response.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """Coupled 2-row layout: top categorical Gantt schedule strip synchronized above dual-axis curves."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    from plot_style import apply_mcm_style

    apply_mcm_style(theme=theme)
    th = get_theme(theme)

    fig = plt.figure(figsize=(6.4, 4.05), constrained_layout=True)
    gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 5.4], hspace=0.14)
    ax_top = fig.add_subplot(gs[0])
    ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

    # Top Gantt strip
    for x0, x1, mode in schedule_segments:
        ax_top.barh(0.0, x1 - x0, left=x0, height=0.62, color=mode_colors[mode], edgecolor="white", linewidth=0.8)
    ax_top.set_yticks([])
    ax_top.set_ylim(-0.45, 0.45)
    ax_top.set_xlim(hours[0], hours[-1])
    ax_top.grid(False)
    for sp in ("top", "right", "left"):
        ax_top.spines[sp].set_visible(False)
    ax_top.tick_params(labelbottom=False, bottom=False)
    mode_handles = [Patch(facecolor=col, edgecolor="none", label=m) for m, col in mode_colors.items()]
    ax_top.legend(
        handles=mode_handles,
        loc="lower right",
        bbox_to_anchor=(1.0, 1.04),
        ncol=len(mode_colors),
        fontsize=7.3,
        handlelength=1.2,
        columnspacing=0.9,
        frameon=False,
    )
    label_panel(ax_top, top_panel_label, theme=theme)

    # Bottom dual-axis continuous response with dedicated top headroom for horizontal legend
    left_styles = [(th["primary"], "-"), (th["secondary"], "--")]
    right_styles = [(th["accent"], "-."), (th["positive"], ":")]
    handles = []
    left_max = 0.0
    for idx, (name, vals) in enumerate(y_left_series.items()):
        col, ls = left_styles[idx % len(left_styles)]
        ln, = ax_bot.plot(hours, vals, color=col, lw=1.75 if idx == 0 else 1.35, ls=ls, label=name)
        handles.append(ln)
        if vals:
            left_max = max(left_max, max(vals))
        if idx == 0:
            ax_bot.fill_between(hours, 0.0, vals, color=th["soft_fill"], alpha=0.45, zorder=0)

    ax_bot.set_xlabel(xlabel)
    ax_bot.set_ylabel(ylabel_left, color=th["primary"])
    ax_bot.tick_params(axis="y", colors=th["primary"])
    ax_bot.set_ylim(0.0, (left_max or 1.0) * 1.28)
    if len(hours) >= 2 and abs(float(hours[0])) < 1e-6 and abs(float(hours[-1]) - 24.0) < 1e-6:
        ax_bot.set_xticks([0, 4, 8, 12, 16, 20, 24])

    ax_r = ax_bot.twinx()
    ax_r.spines["top"].set_visible(False)
    ax_r.spines["right"].set_visible(True)
    ax_r.spines["right"].set_edgecolor(th["accent"])
    ax_r.spines["right"].set_linewidth(0.65)
    ax_r.grid(False)
    right_vals_all: List[float] = []
    for idx, (name, vals) in enumerate(y_right_series.items()):
        col, ls = right_styles[idx % len(right_styles)]
        ln, = ax_r.plot(hours, vals, color=col, lw=1.55, ls=ls, label=name)
        handles.append(ln)
        right_vals_all.extend([float(v) for v in vals])
    if right_vals_all:
        r_min, r_max = min(right_vals_all), max(right_vals_all)
        r_span = (r_max - r_min) or 1.0
        ax_r.set_ylim(r_min - 0.06 * r_span, r_max + 0.28 * r_span)
    ax_r.set_ylabel(ylabel_right, color=th["accent"])
    ax_r.tick_params(axis="y", colors=th["accent"])

    ax_r.legend(
        handles,
        [h.get_label() for h in handles],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.995),
        ncol=min(4, len(handles)),
        fontsize=7.2,
        columnspacing=1.0,
        handlelength=1.8,
        frameon=True,
        facecolor="white",
        edgecolor=th["grid"],
        framealpha=0.95,
    )
    label_panel(ax_bot, bottom_panel_label, theme=theme)

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_three_panel_dashboard(
    entities: Sequence[str],
    panel_a_vals: Sequence[float],
    panel_b_vals: Sequence[float],
    panel_c_before: Sequence[float],
    panel_c_after: Sequence[float],
    *,
    panel_a_title: str = "(a) Baseline Vulnerability",
    panel_b_title: str = "(b) Optimal Allocation",
    panel_c_title: str = "(c) Before vs. After",
    panel_a_xlabel: str = "Vulnerability Score",
    panel_b_xlabel: str = "Retention / Share (%)",
    panel_c_xlabel: str = "Peak Delay / Risk",
    panel_b_threshold: Optional[Tuple[float, str]] = None,
    c_labels: Tuple[str, str] = ("Baseline", "Optimized"),
    theme: Optional[str] = None,
    out_path: str = "figures/fig_three_panel_dashboard.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """1x3 synchronized entity dashboard telling Cause (a) -> Optimization (b) -> Outcome (c)."""
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    n = len(entities)
    fig, (ax_a, ax_b, ax_c) = make_figure(
        "three_panel",
        width=6.5,
        height=max(2.9, 0.30 * n + 0.95),
        ncols=3,
        sharey=True,
        theme=theme,
    )
    th = get_theme(theme)
    y_pos = list(range(n))

    # Panel (a): Semantic non-fading ramp (positive -> secondary -> accent -> warning) so mid-range bars never vanish
    max_a = max(panel_a_vals) if panel_a_vals else 1.0
    min_a = min(panel_a_vals) if panel_a_vals else 0.0
    span_a = (max_a - min_a) or 1.0
    cmap_a = LinearSegmentedColormap.from_list(
        "semantic_risk",
        [th["positive"], th["secondary"], th["accent"], th["warning"]],
        N=256,
    )
    cols_a = [cmap_a((v - min_a) / span_a) for v in panel_a_vals]
    ax_a.barh(y_pos, panel_a_vals, color=cols_a, height=0.62, edgecolor="white", lw=0.5)
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels(entities, fontsize=7.6)
    ax_a.invert_yaxis()
    ax_a.set_xlabel(panel_a_xlabel, fontsize=7.8)
    ax_a.tick_params(axis="x", labelsize=7.4)
    label_panel(ax_a, panel_a_title, theme=theme)

    # Panel (b): Optimization decision with policy threshold line
    ax_b.barh(y_pos, panel_b_vals, color=th["primary"], alpha=0.86, height=0.62, edgecolor="white", lw=0.5)
    if panel_b_threshold is not None:
        tval, tlbl = panel_b_threshold
        ax_b.axvline(tval, color=th["warning"], lw=1.05, ls="--")
        ax_b.text(
            tval + 0.02 * (max(panel_b_vals) or 1.0),
            n - 0.55,
            tlbl,
            fontsize=6.8,
            color=th["warning"],
            va="bottom",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.12", facecolor="white", edgecolor="none", alpha=0.85),
        )
    ax_b.set_xlabel(panel_b_xlabel, fontsize=7.8)
    ax_b.tick_params(axis="x", labelsize=7.4, labelleft=False)
    label_panel(ax_b, panel_b_title, theme=theme)

    # Panel (c): Before vs After grouped horizontal bars
    h = 0.32
    ax_c.barh([y - h / 2 for y in y_pos], panel_c_before, color=th["accent"], alpha=0.78, height=h, label=c_labels[0])
    ax_c.barh([y + h / 2 for y in y_pos], panel_c_after, color=th["positive"], alpha=0.92, height=h, label=c_labels[1])
    ax_c.set_xlabel(panel_c_xlabel, fontsize=7.8)
    ax_c.tick_params(axis="x", labelsize=7.4, labelleft=False)
    ax_c.legend(loc="lower right", fontsize=6.9, frameon=True, facecolor="white", edgecolor="none", framealpha=0.9)
    label_panel(ax_c, panel_c_title, theme=theme)

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved


def plot_radar_and_design_surface(
    radar_axes: Sequence[str],
    radar_series: Dict[str, Sequence[float]],
    surf_x: Sequence[float],
    surf_y: Sequence[float],
    surf_z: Sequence[Sequence[float]],
    *,
    opt_point: Optional[Tuple[float, float, str]] = None,
    surf_xlabel: str = "Design Parameter 1",
    surf_ylabel: str = "Design Parameter 2",
    surf_cbar_label: str = "Objective Score",
    theme: Optional[str] = None,
    out_path: str = "figures/fig_radar_surface.pdf",
    preview_dir: Optional[str] = "artifacts/fig_previews",
) -> str:
    """1x2 multi-modal visual: (a) Multi-scenario Polar Radar + (b) 2D Design-Space Contour Surface."""
    import math
    import matplotlib.pyplot as plt

    from plot_style import apply_mcm_style

    apply_mcm_style(theme=theme)
    th = get_theme(theme)
    pal = th["palette"]

    fig = plt.figure(figsize=(6.5, 3.15), constrained_layout=True)
    ax_r = fig.add_subplot(1, 2, 1, polar=True)
    ax_s = fig.add_subplot(1, 2, 2)

    # Panel (a): Polar radar
    n_ax = len(radar_axes)
    angles = [2.0 * math.pi * i / n_ax for i in range(n_ax)]
    angles_closed = angles + [angles[0]]
    ax_r.set_theta_offset(math.pi / 2.0)
    ax_r.set_theta_direction(-1)
    ax_r.set_xticks(angles)
    ax_r.set_xticklabels(radar_axes, fontsize=7.5, color=th["ink"])
    ax_r.set_ylim(0.0, 1.05)
    ax_r.set_yticks([0.25, 0.5, 0.75, 1.0])
    ax_r.set_yticklabels(["0.25", "0.50", "0.75", "1.0"], fontsize=6.5, color=th["neutral"])
    ax_r.spines["polar"].set_color(th["grid"])
    ax_r.spines["polar"].set_linewidth(0.7)
    ax_r.grid(color=th["grid"], lw=0.5, ls="--")

    for idx, (name, vals) in enumerate(radar_series.items()):
        vc = list(vals) + [vals[0]]
        col = pal[idx % len(pal)]
        ax_r.plot(angles_closed, vc, color=col, lw=1.6, marker="o", ms=3.0, label=name)
        ax_r.fill(angles_closed, vc, color=col, alpha=0.14)
    ax_r.legend(loc="lower center", bbox_to_anchor=(0.5, -0.22), ncol=min(3, len(radar_series)), fontsize=7.1, frameon=False)
    label_panel(ax_r, "(a) Multi-Criteria Trade-Off", theme=theme)

    # Panel (b): Custom theme 2D contour/surface map
    cmap = get_theme_cmap(theme, kind="sequential")
    cf = ax_s.contourf(surf_x, surf_y, surf_z, levels=16, cmap=cmap)
    ax_s.contour(surf_x, surf_y, surf_z, levels=8, colors="white", linewidths=0.45, alpha=0.55)
    if opt_point is not None:
        ox, oy, olabel = opt_point
        ax_s.scatter([ox], [oy], color=th["warning"], marker="*", s=110, edgecolors="white", linewidths=0.6, zorder=5)
        ax_s.text(
            ox,
            oy,
            f"  {olabel}",
            fontsize=7.2,
            fontweight="bold",
            color="white",
            va="center",
            ha="left",
            bbox=dict(boxstyle="round,pad=0.14", facecolor=th["ink"], edgecolor="none", alpha=0.72),
            zorder=6,
        )
    cbar = fig.colorbar(cf, ax=ax_s, fraction=0.048, pad=0.025)
    cbar.set_label(surf_cbar_label, fontsize=7.6)
    cbar.ax.tick_params(labelsize=7.0)
    cbar.outline.set_linewidth(0.5)
    ax_s.set_xlabel(surf_xlabel, fontsize=8.1)
    ax_s.set_ylabel(surf_ylabel, fontsize=8.1)
    ax_s.grid(False)
    for sp in ax_s.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor(th["spine"])
        sp.set_linewidth(0.6)
    label_panel(ax_s, "(b) Design Space Landscape", theme=theme)

    saved = save_vector_pdf(fig, out_path, preview_dir=preview_dir)
    plt.close(fig)
    return saved
