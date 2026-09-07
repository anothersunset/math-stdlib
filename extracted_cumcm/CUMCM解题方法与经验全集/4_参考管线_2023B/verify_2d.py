# -*- coding: utf-8 -*-
"""问题4二维自适应分区的独立校验（在 code 目录下运行：python verify_2d.py）

用与求解不同的分辨率（0.1 m 射线步长、2 m 断面/列步长）独立重建 8 叶
混合取向设计的覆盖与指标。结果 JSON 打印到 stdout。
"""
import json
import numpy as np

import geom
import q4_design as Q
from q4_2d import edges_ns, edges_ew

leaves_np = np.load('out/q4_2d_leaves.npz')
orient = leaves_np['orient']
bounds = leaves_np['bounds']
STEP = 2.0
cell = 5.0
xs_g = np.arange(0.0, float(Q._xs[-1]) + cell / 2, cell)
ys_g = np.arange(0.0, float(Q._ys[-1]) + cell / 2, cell)
M = np.zeros((len(ys_g), len(xs_g)), dtype=np.int16)
total_len = 0.0
excess = 0.0
eta_max = 0.0
min_gap = float('inf')
seg = 0

for i in range(len(orient)):
    o = str(orient[i])
    x0, x1, y0, y1 = bounds[i]
    lines = leaves_np[f'leaf_{i}']
    seg += len(lines)
    total_len += len(lines) * ((x1 - x0) if o == 'EW' else (y1 - y0))
    if o == 'NS':
        ys = np.arange(y0, y1 + STEP / 2, STEP)
        e_p = np.stack([edges_ns(x, ys, +1) for x in lines])
        e_m = np.stack([edges_ns(x, ys, -1) for x in lines])
        rows = np.searchsorted(ys_g, ys)
        for j in range(len(lines)):
            i0 = np.searchsorted(xs_g, lines[j] - e_m[j], side='left')
            i1 = np.searchsorted(xs_g, lines[j] + e_p[j], side='right')
            for r in range(len(ys)):
                M[rows[r], i0[r]:i1[r]] += 1
        Dl = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines])
        Wd = geom.coverage_width(np.maximum(Dl[:-1], Dl[1:]), 0.0, 60.0)
        for j in range(len(lines) - 1):
            s = lines[j + 1] - lines[j]
            eta = 1.0 - s / Wd[j]
            ol = np.clip(e_p[j] + e_m[j + 1] - s, 0, None)
            min_gap = min(min_gap, float(ol.min()))
            mask = (eta > 0.20) & (ol > 0)
            excess += float(np.sum(mask) * STEP)
            eta_max = max(eta_max, float(eta.max()))
    else:
        xs = np.arange(x0, x1 + STEP / 2, STEP)
        e_p = np.stack([edges_ew(y, xs, +1)[0] for y in lines])
        e_m = np.stack([edges_ew(y, xs, -1)[0] for y in lines])
        cols = np.searchsorted(xs_g, xs)
        for j in range(len(lines)):
            i0 = np.searchsorted(ys_g, lines[j] - e_m[j], side='left')
            i1 = np.searchsorted(ys_g, lines[j] + e_p[j], side='right')
            for c in range(len(xs)):
                M[i0[c]:i1[c], cols[c]] += 1
        Dl = np.stack([Q.bilinear(xs, np.full(len(xs), y)) for y in lines])
        Wd = geom.coverage_width(np.maximum(Dl[:-1], Dl[1:]), 0.0, 60.0)
        for j in range(len(lines) - 1):
            s = lines[j + 1] - lines[j]
            eta = 1.0 - s / Wd[j]
            ol = np.clip(e_p[j] + e_m[j + 1] - s, 0, None)
            min_gap = min(min_gap, float(ol.min()))
            mask = (eta > 0.20) & (ol > 0)
            excess += float(np.sum(mask) * STEP)
            eta_max = max(eta_max, float(eta.max()))

print(json.dumps(dict(
    n_seg=int(seg), total_len=float(total_len),
    missed_pct=100.0 * float((M == 0).sum()) / M.size,
    excess_len=float(excess), eta_max=float(eta_max),
    min_gap_m=float(min_gap),
    cov_pct=100.0 * float((M >= 1).sum()) / M.size,
    mult_mean=float(M.mean())), ensure_ascii=False, indent=1))
