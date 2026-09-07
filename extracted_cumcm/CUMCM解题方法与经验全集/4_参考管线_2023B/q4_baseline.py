# -*- coding: utf-8 -*-
"""问题4朴素基线对比：按平均水深等间距布线的后果（在 code 目录下运行）

基线：全区南北向等间距测线，间距 = 0.9 * W(D_mean)（D_mean 为全域平均水深，
对应"平均重叠率 10%"的设计思想）。计算其漏测面积百分比与超 20% 重叠总长，
与本文方案对比。结果 JSON 打印到 stdout。
"""
import json
import numpy as np

import geom
import q4_design as Q

D_mean = float(Q._Z.mean())
s_const = 0.9 * geom.coverage_width(np.array([D_mean]), 0.0, 60.0)[0]
xs_lines = np.arange(30.0, float(Q._xs[-1]) + s_const, s_const)
n = len(xs_lines)
total_len = n * float(Q._ys[-1])

ys = Q.y_samples
e_p = np.stack([Q.swath_edges(x, ys, +1)[0] for x in xs_lines])
e_m = np.stack([Q.swath_edges(x, ys, -1)[0] for x in xs_lines])
left = xs_lines[:, None] - e_m
right = xs_lines[:, None] + e_p

cov_len = np.zeros(len(ys))
for r in range(len(ys)):
    iv = sorted(zip(left[:, r], right[:, r]))
    merged = []
    for a, b in iv:
        if merged and a <= merged[-1][1] + 1e-9:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    cov_len[r] = sum(b - a for a, b in merged)
missed = 100.0 * (1.0 - np.clip(cov_len / float(Q._xs[-1]), 0, 1).mean())

D_lines = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in xs_lines])
W_deep = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]), 0.0, 60.0)
excess = 0.0
for i in range(len(xs_lines) - 1):
    eta = 1.0 - s_const / W_deep[i]
    mask = (eta > 0.20) & ((np.minimum(right[i], right[i + 1])
                            - np.maximum(left[i], left[i + 1])) > 0)
    excess += float(np.sum(mask) * Q.Y_STEP)

print(json.dumps(dict(
    D_mean=D_mean, spacing=float(s_const), n=int(n), total_len=total_len,
    missed_pct=missed, excess_len=excess,
    uncovered_rows_pct=100.0 * float((cov_len < float(Q._xs[-1]) - 1).mean())),
    ensure_ascii=False, indent=1))
