# -*- coding: utf-8 -*-
"""问题3：不同重叠率口径下的条数稳健性检验（在 code 目录下运行）

比较三种常见口径：
  A 本文口径（逐点定义，取等于最紧处）：s = 0.9*W(D(重叠区浅端 R))，R=x_{i+1}+xi_s
  B 用下一线自身水深：s = 0.9*W(D(x_{i+1}))
  C 用当前线水深：s = 0.9*W(D(x_i))
并检验 B、C 口径下重叠区浅端的逐点重叠率是否跌破 10%（即口径是否可行）。
结果 JSON 打印到 stdout。
"""
import json
import numpy as np

import geom

THETA, ALPHA, D0 = 120.0, 1.5, 110.0
PHI = THETA / 2
HALF_X = 2 * geom.NM
LEN_Y = 2 * geom.NM
TANA = np.tan(np.radians(ALPHA))

depth = lambda x: D0 - x * TANA
xi_s = lambda D: float(geom.half_widths(D, np.radians(ALPHA), PHI)[0])
xi_d = lambda D: float(geom.half_widths(D, np.radians(ALPHA), PHI)[1])
Wid = lambda D: xi_s(D) + xi_d(D)


def design(rule):
    x1 = (HALF_X - D0 * xi_s(1.0)) / (1 - TANA * xi_s(1.0))
    pos = [x1]
    while pos[-1] - xi_d(depth(pos[-1])) > -HALF_X:
        xi = pos[-1]
        s = 0.9 * Wid(depth(xi - 0.9 * Wid(depth(xi))))
        for _ in range(60):
            xn = xi - s
            if rule == 'A':
                rhs = 0.9 * Wid(depth(xn + xi_s(depth(xn))))
            elif rule == 'B':
                rhs = 0.9 * Wid(depth(xn))
            else:
                rhs = 0.9 * Wid(depth(xi))
            if abs(rhs - s) < 1e-10:
                break
            s = rhs
        pos.append(xi - s)
    return np.array(pos)


def min_eta_shallow_end(lines):
    """逐对重叠区浅端（最小）逐点重叠率。"""
    out = []
    for i in range(len(lines) - 1):
        s = lines[i] - lines[i + 1]
        R = lines[i + 1] + xi_s(depth(lines[i + 1]))
        out.append((1 - s / Wid(depth(R))) * 100)
    return float(min(out))


res = {}
for rule in ['A', 'B', 'C']:
    lines = design(rule)
    n = len(lines)
    res[rule] = dict(n=n, total_len=n * LEN_Y,
                     total_nm=n * LEN_Y / geom.NM,
                     eta_min_shallow_end=min_eta_shallow_end(lines))
print(json.dumps(res, ensure_ascii=False, indent=1))
