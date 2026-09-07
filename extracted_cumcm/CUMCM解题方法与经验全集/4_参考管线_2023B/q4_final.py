# -*- coding: utf-8 -*-
"""问题4最终方案：6 带分区测线设计（在 code 目录下运行：python q4_final.py）

分带（按地形：南部浅水区/深水角混合带 -> 北部平缓带）：
  [0,1700] [1700,3400] [3400,5100] [5100,6800] [6800,8200] [8200,9260]（米）
每带独立贪心布线，输出：
  out/q4_final_lines.npz  各带测线 x 位置与带范围
  stdout                  汇总指标与逐带统计（JSON，由重定向保存）
"""
import json
import sys
import time
import numpy as np

import geom
import q4_design as Q

BAND_EDGES = [0.0, 1700.0, 3400.0, 5100.0, 6800.0, 8200.0, 9260.0]


def design_band(ya, yb):
    yg = np.arange(ya, yb + Q.Y_STEP / 2, Q.Y_STEP)
    x1 = Q.fixed_point(lambda x: float(np.min(Q.swath_edges(x, yg, -1)[0])), 30.0)
    pos = [x1]
    while True:
        xi_p_cur = Q.swath_edges(pos[-1], yg, +1)[0]

        def g(s):
            return float((xi_p_cur
                          + Q.swath_edges(pos[-1] + s, yg, -1)[0]).min())

        s = Q.fixed_point(g, float(xi_p_cur.min()), iters=40)
        pos.append(pos[-1] + s)
        if pos[-1] + Q.swath_edges(pos[-1], yg, +1)[0].min() >= Q._xs[-1] - 1e-6:
            break
        if len(pos) > 800:
            raise RuntimeError('too many lines')
    return np.array(pos)


def run():
    t0 = time.time()
    bands = []
    all_meta = []
    total_len = 0.0
    excess_len = 0.0
    n_seg = 0
    eta_max_all = 0.0
    cov_min_all = 1.0
    for ya, yb in zip(BAND_EDGES[:-1], BAND_EDGES[1:]):
        lines = design_band(ya, yb)
        k = len(lines)
        n_seg += k
        total_len += k * (yb - ya)
        ys = np.arange(ya, yb + Q.Y_STEP / 2, Q.Y_STEP)
        e_p = np.stack([Q.swath_edges(x, ys, +1)[0] for x in lines])
        e_m = np.stack([Q.swath_edges(x, ys, -1)[0] for x in lines])
        left = lines[:, None] - e_m
        right = lines[:, None] + e_p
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
        cov_frac = np.clip(cov_len / float(Q._xs[-1]), 0, 1)
        cov_min_all = min(cov_min_all, float(cov_frac.min()))
        D_lines = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines])
        W_deep = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]),
                                     0.0, Q.THETA / 2)
        band_excess = 0.0
        eta_max_band = 0.0
        gap_min = float('inf')
        for i in range(k - 1):
            s = lines[i + 1] - lines[i]
            eta = 1.0 - s / W_deep[i]
            ol = np.clip(np.minimum(right[i], right[i + 1])
                         - np.maximum(left[i], left[i + 1]), 0, None)
            gap_min = min(gap_min, float(ol.min()))
            mask = (eta > 0.20) & (ol > 0)
            band_excess += float(np.sum(mask) * Q.Y_STEP)
            eta_max_band = max(eta_max_band, float(eta.max()))
        excess_len += band_excess
        eta_max_all = max(eta_max_all, eta_max_band)
        bands.append(lines)
        all_meta.append(dict(ya=ya, yb=yb, n=k, span=yb - ya,
                             x_first=float(lines[0]), x_last=float(lines[-1]),
                             s_min=float(np.diff(lines).min()),
                             s_max=float(np.diff(lines).max()),
                             gap_min=gap_min, excess=band_excess,
                             eta_max=eta_max_band,
                             cov_frac_min=float(cov_frac.min())))
        print(f'带 y=[{ya:.0f},{yb:.0f}] n={k} 总长={k*(yb-ya)/1000:.1f} km '
              f'超20%长={band_excess/1000:.1f} km 最大eta={eta_max_band*100:.1f}% '
              f'最小间隙={gap_min:.4f} m', file=sys.stderr)
    result = dict(
        design='6-band partitioned N-S survey',
        n_seg=n_seg, total_len=total_len,
        missed_pct=100.0 * (1.0 - cov_min_all),
        excess_len=excess_len, eta_max=eta_max_all,
        cov_frac_min=cov_min_all,
        bands=all_meta, runtime_s=time.time() - t0)
    save_kw = dict(edges=np.array(BAND_EDGES))
    for bi, lines in enumerate(bands):
        save_kw[f'band_{bi}'] = lines
    np.savez('out/q4_final_lines.npz', **save_kw)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    _ = sys


if __name__ == '__main__':
    run()
