"""Pure-stdlib L3 basic statistical & vector checkers (with optional SciPy cross-check).

Each function signature is ``f(payload: dict) -> dict`` and returns an
evidence-bearing result (kind='executable') conforming to
``specs/contracts/evidence.schema.json``.
"""
from __future__ import annotations

import math
from typing import Any


def _nums(payload: dict, key: str) -> list[float]:
    vals = payload.get(key)
    if not isinstance(vals, (list, tuple)) or not vals:
        raise ValueError(f"payload {key!r} must be a non-empty list of numbers")
    out = [float(v) for v in vals]
    if any(math.isnan(x) or math.isinf(x) for x in out):
        raise ValueError(f"payload {key!r} contains NaN or Inf")
    return out


def _chi2_sf_stdlib(x: float, df: int) -> float:
    """Upper tail survival function P(Chi2(df) >= x) using regularized upper incomplete gamma.

    Pure-stdlib implementation accurate to ~1e-10; uses series expansion for
    small x and Lentz continued fraction for large x.
    """
    if x <= 0.0:
        return 1.0
    if df <= 0:
        return 0.0
    a = df / 2.0
    z = x / 2.0
    gln = math.lgamma(a)
    if z < a + 1.0:
        # Series for lower incomplete gamma P(a, z), then Q = 1 - P
        ap = a
        term = 1.0 / a
        total = term
        for _ in range(200):
            ap += 1.0
            term *= z / ap
            total += term
            if abs(term) < abs(total) * 1e-12:
                break
        p_lower = total * math.exp(-z + a * math.log(z) - gln)
        return max(0.0, min(1.0, 1.0 - p_lower))
    # Lentz continued fraction for upper incomplete gamma Q(a, z)
    fpmin = 1e-300
    b = z + 1.0 - a
    c = 1.0 / fpmin
    d = 1.0 / b if abs(b) > fpmin else 1.0 / fpmin
    h = d
    for i in range(1, 200):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < fpmin:
            d = fpmin
        c = b + an / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    q_upper = math.exp(-z + a * math.log(z) - gln) * h
    return max(0.0, min(1.0, q_upper))


def _chi2_sf(x: float, df: int) -> tuple[float, str]:
    """Compute chi-square upper-tail p-value; uses scipy.stats.chi2 when available."""
    try:
        from scipy.stats import chi2  # type: ignore
        return float(chi2.sf(x, df)), "scipy.stats.chi2"
    except Exception:
        return _chi2_sf_stdlib(x, df), "stdlib_incomplete_gamma"


def weights_sum(payload: dict) -> dict[str, Any]:
    weights = _nums(payload, "weights")
    tol = float(payload.get("tolerance", 1e-6))
    allow_negative = bool(payload.get("allow_negative", False))
    total = sum(weights)
    diff = abs(total - 1.0)
    has_neg = (not allow_negative) and any(w < -tol for w in weights)
    ok = (diff <= tol) and not has_neg
    if has_neg:
        msg = f"存在负权重（min={min(weights):.6f}），评价权重须非负且和为 1"
    elif ok:
        msg = f"权重和为 {total:.6f}，|和-1|={diff:.2e}（容差 {tol:.1e}）"
    else:
        msg = f"权重和为 {total:.6f}，偏离 1 达 {diff:.2e}（容差 {tol:.1e}）"
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {"weights": weights, "sum": total, "diff": diff, "tolerance": tol, "has_negative": has_neg},
        "executed_by": "python:checks.basic:weights_sum",
    }


def probabilities_sum(payload: dict) -> dict[str, Any]:
    probs = _nums(payload, "probabilities")
    tol = float(payload.get("tolerance", 1e-6))
    total = sum(probs)
    diff = abs(total - 1.0)
    out_of_unit = any(p < -tol or p > 1.0 + tol for p in probs)
    ok = (diff <= tol) and not out_of_unit
    if out_of_unit:
        msg = f"概率元素越界 [0,1]（min={min(probs):.4f}, max={max(probs):.4f}）"
    elif ok:
        msg = f"概率和为 {total:.6f}，|和-1|={diff:.2e}（容差 {tol:.1e}）"
    else:
        msg = f"概率和为 {total:.6f}，偏离 1 达 {diff:.2e}（容差 {tol:.1e}）"
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": msg,
        "evidence": {"probabilities": probs, "sum": total, "diff": diff, "tolerance": tol, "out_of_unit": out_of_unit},
        "executed_by": "python:checks.basic:probabilities_sum",
    }


def scores_range(payload: dict) -> dict[str, Any]:
    values = _nums(payload, "values")
    lo = float(payload.get("lo", 0.0))
    hi = float(payload.get("hi", 1.0))
    vals_min, vals_max = min(values), max(values)
    ok = lo <= vals_min and vals_max <= hi
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": (f"所有值均在 [{lo}, {hi}] 内（min={vals_min:.4f}, max={vals_max:.4f}）"
                    if ok else
                    f"值域超出 [{lo}, {hi}]：min={vals_min:.4f}, max={vals_max:.4f}"),
        "evidence": {"values": values, "min": vals_min, "max": vals_max, "lo": lo, "hi": hi},
        "executed_by": "python:checks.basic:scores_range",
    }


def residual_whiteness(payload: dict) -> dict[str, Any]:
    """Ljung-Box Q whiteness test + Bartlett ACF band on ordered residuals."""
    residuals = _nums(payload, "residuals")
    max_lag = int(payload.get("max_lag", 1))
    alpha = float(payload.get("alpha", 0.05))
    n = len(residuals)
    if n < 3:
        return {
            "kind": "executable",
            "status": "error",
            "severity": "error",
            "message": f"残差样本量 {n} 过小，无法检验白噪声",
            "evidence": {"sample_size": n},
            "executed_by": "python:checks.basic:residual_whiteness",
        }
    mean = sum(residuals) / n
    denom = sum((x - mean) ** 2 for x in residuals)
    if denom == 0:
        return {
            "kind": "executable",
            "status": "fail",
            "severity": "error",
            "message": "残差方差为 0，序列恒定，不满足白噪声要求",
            "evidence": {"sample_size": n, "variance": 0.0},
            "executed_by": "python:checks.basic:residual_whiteness",
        }
    k = max(1, min(max_lag, n // 3))
    acf: dict[str, float] = {}
    q_stat = 0.0
    for lag in range(1, k + 1):
        num = sum((residuals[i] - mean) * (residuals[i + lag] - mean) for i in range(n - lag))
        rk = num / denom
        acf[str(lag)] = rk
        q_stat += (rk * rk) / (n - lag)
    q_stat *= n * (n + 2)
    p_value, p_backend = _chi2_sf(q_stat, k)
    threshold = 1.96 / math.sqrt(n)
    max_abs_acf = max(abs(v) for v in acf.values()) if acf else 0.0
    # Pass when Ljung-Box does not reject white noise (p >= alpha) AND max|ACF| <= Bartlett band
    ok = (p_value >= alpha) and (max_abs_acf <= threshold)
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": (
            f"Ljung-Box Q={q_stat:.4f} (df={k}, p={p_value:.4f} >= {alpha}), "
            f"max|ACF|={max_abs_acf:.4f} <= {threshold:.4f} -> 近似白噪声"
            if ok else
            f"残差存在显著自相关（Ljung-Box Q={q_stat:.4f}, p={p_value:.4f}, "
            f"max|ACF|={max_abs_acf:.4f}, 阈值 {threshold:.4f}），模型可能未充分提取信息"
        ),
        "evidence": {
            "sample_size": n,
            "max_lag": k,
            "alpha": alpha,
            "ljung_box_q": round(q_stat, 6),
            "p_value": round(p_value, 6),
            "p_value_backend": p_backend,
            "threshold": threshold,
            "autocorrelations": acf,
            "max_abs_acf": max_abs_acf,
        },
        "executed_by": "python:checks.basic:residual_whiteness",
    }


CHECKERS_BASIC = {
    "weights_sum": weights_sum,
    "probabilities_sum": probabilities_sum,
    "scores_range": scores_range,
    "residual_whiteness": residual_whiteness,
}
