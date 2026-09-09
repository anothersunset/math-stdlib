"""Pure-stdlib L3 executable checkers.

Each function signature is ``f(payload: dict) -> dict`` and returns an
evidence-bearing result (kind='executable') conforming to the evidence schema.
Unknown/invalid payloads raise ``ValueError`` (or are reported as status='error').
"""
from __future__ import annotations

import math
from typing import Any


def _nums(payload: dict, key: str) -> list[float]:
    vals = payload.get(key)
    if not isinstance(vals, (list, tuple)) or not vals:
        raise ValueError(f"payload {key!r} must be a non-empty list of numbers")
    return [float(v) for v in vals]


def weights_sum(payload: dict) -> dict[str, Any]:
    weights = _nums(payload, "weights")
    tol = float(payload.get("tolerance", 1e-6))
    total = sum(weights)
    diff = abs(total - 1.0)
    ok = diff <= tol
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": (f"权重和为 {total:.6f}，|和-1|={diff:.2e}（容差 {tol:.1e}）"
                    if ok else
                    f"权重和为 {total:.6f}，偏离 1 达 {diff:.2e}（容差 {tol:.1e}）"),
        "evidence": {"weights": weights, "sum": total, "diff": diff, "tolerance": tol},
        "executed_by": "python:checks.basic:weights_sum",
    }


def probabilities_sum(payload: dict) -> dict[str, Any]:
    probs = _nums(payload, "probabilities")
    tol = float(payload.get("tolerance", 1e-6))
    total = sum(probs)
    diff = abs(total - 1.0)
    ok = diff <= tol
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": (f"概率和为 {total:.6f}，|和-1|={diff:.2e}（容差 {tol:.1e}）"
                    if ok else
                    f"概率和为 {total:.6f}，偏离 1 达 {diff:.2e}（容差 {tol:.1e}）"),
        "evidence": {"probabilities": probs, "sum": total, "diff": diff, "tolerance": tol},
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
    residuals = _nums(payload, "residuals")
    max_lag = int(payload.get("max_lag", 1))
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
    for lag in range(1, k + 1):
        num = sum((residuals[i] - mean) * (residuals[i + lag] - mean) for i in range(n - lag))
        acf[str(lag)] = num / denom
    threshold = 1.96 / math.sqrt(n)
    max_abs_acf = max(abs(v) for v in acf.values()) if acf else 0.0
    ok = max_abs_acf <= threshold
    return {
        "kind": "executable",
        "status": "pass" if ok else "fail",
        "severity": "info" if ok else "error",
        "message": (f"残差滞后1..{k}自相关均 ≤ {threshold:.4f}（max={max_abs_acf:.4f}）→ 近似白噪声"
                    if ok else
                    f"残差存在显著自相关（max|ACF|={max_abs_acf:.4f} > {threshold:.4f}），"
                    "模型可能未充分提取信息"),
        "evidence": {"sample_size": n, "max_lag": k, "threshold": threshold,
                     "autocorrelations": acf, "max_abs_acf": max_abs_acf},
        "executed_by": "python:checks.basic:residual_whiteness",
    }


CHECKERS_BASIC = {
    "weights_sum": weights_sum,
    "probabilities_sum": probabilities_sum,
    "scores_range": scores_range,
    "residual_whiteness": residual_whiteness,
}
