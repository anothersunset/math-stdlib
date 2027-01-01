"""L3 executable mathematical checkers for MCM/ICM Tracks C, D, E.

Pure-stdlib implementations (with deterministic numerical precision):
- ahp_consistency: Saaty pairwise matrix reciprocity, eigenvector weights, CI/CR < 0.1 (Track E)
- optimization_feasibility: constraint satisfaction, integrality, optimality gap (Track D)
- cv_leakage_and_metrics: train/test overlap, temporal leakage, exact RMSE/MAE/R2 & reported claim cross-check (Track C)
- network_metrics: graph validity, components, density, reported stats & attack-curve monotonicity (Track D)
- sensitivity_completeness: multi-parameter, multi-level perturbation real execution check (C/D/E universal)
"""
from __future__ import annotations

import math
from collections import deque
from typing import Any

# Standard Saaty Random Consistency Index (RI) for n = 1..15
SAATY_RI = {
    1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
    11: 1.51, 12: 1.48, 13: 1.56, 14: 1.57, 15: 1.59,
}


def ahp_consistency(payload: dict) -> dict[str, Any]:
    """Verify an AHP pairwise judgment matrix via power iteration (lambda_max, CI, CR)."""
    raw = payload.get("matrix")
    if not isinstance(raw, (list, tuple)) or len(raw) < 2:
        raise ValueError("payload 'matrix' must be an n x n list (n >= 2)")
    n = len(raw)
    if n > 15:
        raise ValueError(f"AHP matrix dimension n={n} exceeds Saaty RI table (max 15)")
    mat: list[list[float]] = []
    for row in raw:
        if not isinstance(row, (list, tuple)) or len(row) != n:
            raise ValueError("AHP 'matrix' must be square")
        f_row = [float(x) for x in row]
        if any(math.isnan(x) or math.isinf(x) or x <= 0.0 for x in f_row):
            return {
                "kind": "executable",
                "status": "fail",
                "severity": "error",
                "message": "AHP matrix contains non-positive, NaN, or Inf entries",
                "evidence": {"n": n, "valid_entries": False},
                "executed_by": "python:checks.modeling:ahp_consistency",
            }
        mat.append(f_row)

    recip_tol = float(payload.get("reciprocal_tol", 1e-2))
    cr_threshold = float(payload.get("cr_threshold", 0.10))
    diag_errors: list[dict[str, Any]] = []
    recip_errors: list[dict[str, Any]] = []
    for i in range(n):
        if abs(mat[i][i] - 1.0) > recip_tol:
            diag_errors.append({"i": i, "val": mat[i][i]})
        for j in range(i + 1, n):
            prod = mat[i][j] * mat[j][i]
            if abs(prod - 1.0) > recip_tol:
                recip_errors.append({"i": i, "j": j, "product": round(prod, 6)})

    # Power iteration for principal eigenvector of positive matrix
    w = [1.0 / n] * n
    for _ in range(300):
        aw = [sum(mat[i][j] * w[j] for j in range(n)) for i in range(n)]
        s = sum(aw)
        if s <= 0:
            break
        w_next = [x / s for x in aw]
        if max(abs(w_next[i] - w[i]) for i in range(n)) < 1e-12:
            w = w_next
            break
        w = w_next

    aw = [sum(mat[i][j] * w[j] for j in range(n)) for i in range(n)]
    lambda_max = sum(aw[i] / w[i] for i in range(n)) / n
    ci = 0.0 if n <= 2 else max(0.0, (lambda_max - n) / (n - 1))
    ri = SAATY_RI[n]
    cr = 0.0 if ri == 0.0 else ci / ri

    ok = (not diag_errors) and (not recip_errors) and (cr < cr_threshold)
    if diag_errors or recip_errors:
        msg = f"AHP matrix violates diagonal/reciprocity rules (diag_err={len(diag_errors)}, recip_err={len(recip_errors)})"
    elif ok:
        msg = f"AHP consistency passed: n={n}, lambda_max={lambda_max:.4f}, CI={ci:.4f}, CR={cr:.4f} < {cr_threshold}"
    else:
        msg = f"AHP consistency FAILED: CR={cr:.4f} >= {cr_threshold} (lambda_max={lambda_max:.4f}, CI={ci:.4f}); revise judgment matrix"

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "n": n,
            "weights": [round(x, 6) for x in w],
            "lambda_max": round(lambda_max, 6),
            "ci": round(ci, 6),
            "ri": ri,
            "cr": round(cr, 6),
            "cr_threshold": cr_threshold,
            "diag_errors": diag_errors,
            "reciprocal_errors": recip_errors,
        },
        "executed_by": "python:checks.modeling:ahp_consistency",
    }


def _eval_lhs(constraint: dict, solution: Any) -> float:
    if "lhs" in constraint:
        return float(constraint["lhs"])
    coeffs = constraint.get("coeffs")
    if coeffs is None:
        raise ValueError(f"constraint {constraint.get('name', '?')!r} needs 'lhs' or 'coeffs'")
    if isinstance(coeffs, dict):
        if not isinstance(solution, dict):
            raise ValueError("dict 'coeffs' requires dict 'solution'")
        return sum(float(c) * float(solution[k]) for k, c in coeffs.items())
    if isinstance(coeffs, (list, tuple)) and isinstance(solution, (list, tuple)):
        if len(coeffs) != len(solution):
            raise ValueError("list 'coeffs' length must match 'solution'")
        return sum(float(c) * float(x) for c, x in zip(coeffs, solution))
    raise ValueError("incompatible 'coeffs' and 'solution' types")


def optimization_feasibility(payload: dict) -> dict[str, Any]:
    """Check constraint feasibility, variable integrality, and optional optimality gap."""
    constraints = payload.get("constraints")
    if not isinstance(constraints, (list, tuple)) or not constraints:
        raise ValueError("payload 'constraints' must be a non-empty list")
    solution = payload.get("solution", {})
    default_tol = float(payload.get("tolerance", 1e-6))

    violations: list[dict[str, Any]] = []
    max_violation = 0.0
    for idx, c in enumerate(constraints):
        if not isinstance(c, dict):
            raise ValueError(f"constraint[{idx}] must be a dict")
        name = str(c.get("name", f"c{idx}"))
        op = str(c.get("op", "<=")).strip()
        rhs = float(c["rhs"])
        tol = float(c.get("tol", default_tol))
        lhs = _eval_lhs(c, solution)
        if op == "<=":
            viol = max(0.0, lhs - rhs)
        elif op == ">=":
            viol = max(0.0, rhs - lhs)
        elif op in ("==", "="):
            viol = abs(lhs - rhs)
        else:
            raise ValueError(f"unsupported constraint op {op!r} (expected <=, >=, ==)")
        if viol > max_violation:
            max_violation = viol
        if viol > tol:
            violations.append({"name": name, "lhs": lhs, "op": op, "rhs": rhs, "violation": viol, "tol": tol})

    int_violations: list[dict[str, Any]] = []
    int_tol = float(payload.get("int_tol", 1e-5))
    for var in payload.get("integer_vars") or []:
        val = float(solution[var]) if isinstance(solution, dict) else float(solution[int(var)])
        dist = abs(val - round(val))
        if dist > int_tol:
            int_violations.append({"var": var, "value": val, "distance_to_int": dist})

    gap_info: dict[str, Any] = {}
    gap_ok = True
    if "objective" in payload and "bound" in payload:
        obj = float(payload["objective"])
        bnd = float(payload["bound"])
        denom = max(abs(bnd), abs(obj), 1e-12)
        gap = abs(obj - bnd) / denom
        max_gap = float(payload.get("max_gap", 0.05))
        gap_ok = gap <= max_gap
        gap_info = {"objective": obj, "bound": bnd, "gap": round(gap, 6), "max_gap": max_gap, "gap_ok": gap_ok}

    ok = (not violations) and (not int_violations) and gap_ok
    if ok:
        msg = f"Optimization solution feasible across {len(constraints)} constraint(s) (max_violation={max_violation:.2e})"
    else:
        parts = []
        if violations:
            parts.append(f"{len(violations)} constraint violation(s) (max={max_violation:.2e})")
        if int_violations:
            parts.append(f"{len(int_violations)} integrality violation(s)")
        if not gap_ok:
            parts.append(f"optimality gap {gap_info['gap']:.4f} > {gap_info['max_gap']}")
        msg = "Optimization check FAILED: " + "; ".join(parts)

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "num_constraints": len(constraints),
            "max_violation": max_violation,
            "violations": violations,
            "integrality_violations": int_violations,
            "optimality_gap": gap_info,
        },
        "executed_by": "python:checks.modeling:optimization_feasibility",
    }


def cv_leakage_and_metrics(payload: dict) -> dict[str, Any]:
    """Verify ML/forecasting evaluation: zero train/test overlap, temporal ordering, and exact metrics."""
    y_true = [float(x) for x in payload.get("y_true", [])]
    y_pred = [float(x) for x in payload.get("y_pred", [])]
    if len(y_true) < 2 or len(y_true) != len(y_pred):
        raise ValueError("'y_true' and 'y_pred' must be equal-length numeric lists with >= 2 items")
    if any(math.isnan(x) or math.isinf(x) for x in y_true + y_pred):
        raise ValueError("'y_true' or 'y_pred' contains NaN/Inf")

    n = len(y_true)
    errors = [p - t for t, p in zip(y_true, y_pred)]
    mae = sum(abs(e) for e in errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    mean_y = sum(y_true) / n
    ss_tot = sum((t - mean_y) ** 2 for t in y_true)
    ss_res = sum(e * e for e in errors)
    r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 0 else 0.0

    # Leakage checks
    train_ids = payload.get("train_ids")
    test_ids = payload.get("test_ids")
    overlap_count = 0
    temporal_leakage = False
    if isinstance(train_ids, (list, tuple)) and isinstance(test_ids, (list, tuple)):
        overlap_count = len(set(train_ids) & set(test_ids))
        if payload.get("temporal") and train_ids and test_ids:
            try:
                if max(train_ids) >= min(test_ids):
                    temporal_leakage = True
            except TypeError:
                temporal_leakage = True

    # Cross-check reported metrics against computed values
    reported = payload.get("reported") or {}
    tol = float(payload.get("tolerance", 1e-2))
    computed = {"rmse": rmse, "mae": mae, "r2": r2}
    mismatches: list[dict[str, Any]] = []
    if isinstance(reported, dict):
        for k, rep_val in reported.items():
            kl = k.lower()
            if kl in computed:
                diff = abs(float(rep_val) - computed[kl])
                if diff > tol:
                    mismatches.append({"metric": kl, "reported": float(rep_val), "computed": round(computed[kl], 6), "diff": round(diff, 6)})

    # Optional baseline improvement check
    baseline_failed = False
    baseline_rmse = payload.get("baseline_rmse")
    if baseline_rmse is not None and rmse > float(baseline_rmse):
        baseline_failed = True

    ok = (overlap_count == 0) and (not temporal_leakage) and (not mismatches) and (not baseline_failed)
    issues = []
    if overlap_count > 0:
        issues.append(f"train/test overlap={overlap_count}")
    if temporal_leakage:
        issues.append("temporal leakage (max train >= min test)")
    if mismatches:
        issues.append(f"{len(mismatches)} reported metric mismatch(es)")
    if baseline_failed:
        issues.append(f"RMSE {rmse:.4f} worse than baseline {float(baseline_rmse):.4f}")

    msg = (
        f"ML/CV check passed: n={n}, RMSE={rmse:.4f}, MAE={mae:.4f}, R2={r2:.4f}, zero leakage"
        if ok else
        "ML/CV check FAILED: " + "; ".join(issues)
    )

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "sample_size": n,
            "computed": {k: round(v, 6) for k, v in computed.items()},
            "overlap_count": overlap_count,
            "temporal_leakage": temporal_leakage,
            "reported_mismatches": mismatches,
            "baseline_failed": baseline_failed,
        },
        "executed_by": "python:checks.modeling:cv_leakage_and_metrics",
    }


def network_metrics(payload: dict) -> dict[str, Any]:
    """Validate graph integrity, structural stats, connectivity, and attack-curve monotonicity."""
    nodes = payload.get("nodes")
    edges = payload.get("edges")
    if not isinstance(nodes, (list, tuple)) or not nodes:
        raise ValueError("payload 'nodes' must be a non-empty list")
    if not isinstance(edges, (list, tuple)):
        raise ValueError("payload 'edges' must be a list of [u, v] or [u, v, w]")

    directed = bool(payload.get("directed", False))
    node_set = set(nodes)
    adj: dict[Any, set[Any]] = {u: set() for u in node_set}
    undir_adj: dict[Any, set[Any]] = {u: set() for u in node_set}
    invalid_edges: list[Any] = []
    seen_edges: set[tuple[Any, Any]] = set()
    for e in edges:
        if not isinstance(e, (list, tuple)) or len(e) < 2:
            invalid_edges.append(e)
            continue
        u, v = e[0], e[1]
        if u not in node_set or v not in node_set:
            invalid_edges.append(list(e))
            continue
        if len(e) >= 3:
            w = float(e[2])
            if math.isnan(w) or math.isinf(w):
                invalid_edges.append(list(e))
                continue
        key = (u, v) if directed else (min(str(u), str(v)), max(str(u), str(v)))
        seen_edges.add(key)
        adj[u].add(v)
        undir_adj[u].add(v)
        undir_adj[v].add(u)
        if not directed:
            adj[v].add(u)

    n = len(node_set)
    m = len(seen_edges)
    max_edges = n * (n - 1) if directed else n * (n - 1) / 2
    density = (m / max_edges) if max_edges > 0 else 0.0
    avg_degree = (m / n) if directed else (2.0 * m / n)

    # Weakly connected components via BFS
    visited: set[Any] = set()
    components = 0
    for start in node_set:
        if start in visited:
            continue
        components += 1
        q = deque([start])
        visited.add(start)
        while q:
            cur = q.popleft()
            for nb in undir_adj[cur]:
                if nb not in visited:
                    visited.add(nb)
                    q.append(nb)

    require_connected = bool(payload.get("require_connected", False))
    conn_failed = require_connected and components > 1

    # Verify optional reported network stats
    reported = payload.get("reported") or {}
    tol = float(payload.get("tolerance", 1e-2))
    computed = {
        "num_nodes": float(n),
        "num_edges": float(m),
        "density": density,
        "avg_degree": avg_degree,
        "components": float(components),
    }
    mismatches: list[dict[str, Any]] = []
    if isinstance(reported, dict):
        for k, rv in reported.items():
            if k in computed and abs(float(rv) - computed[k]) > tol:
                mismatches.append({"metric": k, "reported": float(rv), "computed": round(computed[k], 6)})

    # Optional robustness curve check: giant_component_ratio in [0,1] and non-increasing with removed_frac
    curve_issues: list[str] = []
    curve = payload.get("robustness_curve")
    if isinstance(curve, (list, tuple)) and curve:
        ordered = sorted(curve, key=lambda item: float(item["removed_frac"]))
        prev_ratio = None
        for pt in ordered:
            frac = float(pt["removed_frac"])
            ratio = float(pt["giant_component_ratio"])
            if not (0.0 <= frac <= 1.0) or not (0.0 <= ratio <= 1.0):
                curve_issues.append(f"out-of-range point ({frac}, {ratio})")
            if prev_ratio is not None and ratio > prev_ratio + 1e-6:
                curve_issues.append(f"non-monotone robustness jump {prev_ratio:.4f} -> {ratio:.4f}")
            prev_ratio = ratio

    ok = (not invalid_edges) and (not conn_failed) and (not mismatches) and (not curve_issues)
    msg = (
        f"Network check passed: |V|={n}, |E|={m}, density={density:.4f}, components={components}"
        if ok else
        f"Network check FAILED: invalid_edges={len(invalid_edges)}, conn_failed={conn_failed}, "
        f"mismatches={len(mismatches)}, curve_issues={len(curve_issues)}"
    )

    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "num_nodes": n,
            "num_edges": m,
            "directed": directed,
            "density": round(density, 6),
            "avg_degree": round(avg_degree, 6),
            "components": components,
            "invalid_edges": invalid_edges,
            "reported_mismatches": mismatches,
            "curve_issues": curve_issues,
        },
        "executed_by": "python:checks.modeling:network_metrics",
    }


def sensitivity_completeness(payload: dict) -> dict[str, Any]:
    """Verify real multi-parameter, multi-level sensitivity experiments were executed."""
    experiments = payload.get("experiments")
    if not isinstance(experiments, (list, tuple)) or not experiments:
        raise ValueError("payload 'experiments' must be a non-empty list of parameter sweep dicts")
    min_params = int(payload.get("min_params", 2))
    min_levels = int(payload.get("min_levels", 3))

    distinct_params: set[str] = set()
    per_param: list[dict[str, Any]] = []
    issues: list[str] = []
    any_nonconstant = False

    for idx, exp in enumerate(experiments):
        if not isinstance(exp, dict):
            issues.append(f"experiment[{idx}] is not a dict")
            continue
        pname = str(exp.get("param", "")).strip()
        if not pname:
            issues.append(f"experiment[{idx}] missing 'param'")
            continue
        distinct_params.add(pname)
        levels = exp.get("levels") or exp.get("deltas") or []
        outputs = exp.get("outputs") or []
        if not isinstance(levels, (list, tuple)) or not isinstance(outputs, (list, tuple)):
            issues.append(f"{pname}: 'levels' and 'outputs' must be lists")
            continue
        if len(levels) != len(outputs):
            issues.append(f"{pname}: len(levels)={len(levels)} != len(outputs)={len(outputs)}")
            continue
        f_levels = [float(x) for x in levels]
        f_outputs = [float(x) for x in outputs]
        if any(math.isnan(x) or math.isinf(x) for x in f_levels + f_outputs):
            issues.append(f"{pname}: contains NaN or Inf")
            continue
        uniq_levels = len(set(f_levels))
        if uniq_levels < min_levels:
            issues.append(f"{pname}: only {uniq_levels} distinct perturbation levels (need >= {min_levels})")
        lo_out, hi_out = min(f_outputs), max(f_outputs)
        base = abs(f_outputs[len(f_outputs) // 2])
        rel_swing = (hi_out - lo_out) / max(base, 1e-12)
        if hi_out - lo_out > 1e-12:
            any_nonconstant = True
        per_param.append({
            "param": pname,
            "num_levels": uniq_levels,
            "min_output": lo_out,
            "max_output": hi_out,
            "relative_swing": round(rel_swing, 6),
        })

    if len(distinct_params) < min_params:
        issues.append(f"only {len(distinct_params)} parameter(s) tested (need >= {min_params})")
    if not any_nonconstant and not payload.get("invariant_expected", False):
        issues.append("all parameter sweeps produced identically constant outputs (suspected placeholder)")

    ok = len(issues) == 0
    msg = (
        f"Sensitivity check passed: {len(distinct_params)} parameter(s) swept across >= {min_levels} levels"
        if ok else
        "Sensitivity check FAILED: " + "; ".join(issues)
    )
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {
            "num_params": len(distinct_params),
            "min_params": min_params,
            "min_levels": min_levels,
            "per_param": per_param,
            "issues": issues,
        },
        "executed_by": "python:checks.modeling:sensitivity_completeness",
    }


CHECKERS_MODELING = {
    "ahp_consistency": ahp_consistency,
    "optimization_feasibility": optimization_feasibility,
    "cv_leakage_and_metrics": cv_leakage_and_metrics,
    "network_metrics": network_metrics,
    "sensitivity_completeness": sensitivity_completeness,
}
