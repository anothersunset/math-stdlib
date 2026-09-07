# -*- coding: utf-8 -*-
"""问题4：基于真实水深数据的测线设计（在 code 目录下运行：python q4_design.py）

数据：out/ 目录下的网格文件（由 prep_data.py 从附件.xlsx 导出），
0.02 海里（37.04 m）步长，东西 4 海里 × 南北 5 海里，水深 20.0~197.2 m。
地形：西南偏中约 20 m 浅水区，东南角约 197 m 最深，等深线大体南北走向。

方法：
  1) 网格双线性插值得到连续水深曲面 D(x,y)；
  2) 条带边缘用最外波束射线与插值曲面求交精确确定：
       xi_±(y) = min{ xi>0 : xi*cot(phi) >= D(x ± xi, y) }
  3) 测线方向取南北向（等深线总体走向）；与东西向的精确对比见 q4_compare.py；
  4) 贪心布线：自西向东，第 1 条西缘恰好覆盖 x=0，相邻间距取
        s_i = min_y [ xi_+^{(i)}(y) + xi_-^{(i+1)}(y) ]
     即在保证处处相连（无漏测缝隙）前提下取最大间距；总长度与重叠率
     均随间距增大而改善，故该设计对两项指标同时最优（Pareto 最优）；
  5) 指标：总长度、漏测面积百分比、重叠率超 20% 部分总长度
     （截面重叠率 = 1 - s / W(D_deep)，D_deep 取相邻两线中较深者的水深）。
  输出：测线位置 out/q4_lines.npy；汇总与逐对指标以 JSON 打印到标准输出，
  由运行命令重定向保存（脚本本身不做文本文件写入）。
"""
import json
import sys
import time
import numpy as np

import geom

THETA = 120.0
PHI = np.radians(THETA / 2)
NM = geom.NM
COT = 1.0 / np.tan(PHI)

_xs = np.load('out/xs.npy') * NM   # 0..7408 m
_ys = np.load('out/ys.npy') * NM   # 0..9260 m
_Z = np.load('out/Z.npy')          # 水深 m, (251,201)


def bilinear(x, y):
    """向量双线性插值 D(x,y)，越界截断到数据边界。"""
    x = np.clip(np.asarray(x, float), _xs[0], _xs[-1])
    y = np.clip(np.asarray(y, float), _ys[0], _ys[-1])
    i = np.clip(np.searchsorted(_xs, x) - 1, 0, len(_xs) - 2)
    j = np.clip(np.searchsorted(_ys, y) - 1, 0, len(_ys) - 2)
    tx = (x - _xs[i]) / (_xs[i + 1] - _xs[i])
    ty = (y - _ys[j]) / (_ys[j + 1] - _ys[j])
    return ((_Z[j, i] * (1 - tx) + _Z[j, i + 1] * tx) * (1 - ty)
            + (_Z[j + 1, i] * (1 - tx) + _Z[j + 1, i + 1] * tx) * ty)


XI_STEP = 0.5


def swath_edges(x_line, y_grid, side):
    """南北向测线 x=x_line，各横断面 y 上 side(+1/-1) 侧最外波束的水平距离。"""
    y_grid = np.atleast_1d(np.asarray(y_grid, float))
    D0 = bilinear(np.full(len(y_grid), x_line), y_grid)
    xi_cap = float((D0.max() + 40.0) * np.tan(PHI) + 60.0)
    n = int(np.ceil(xi_cap / XI_STEP))
    xi = XI_STEP * np.arange(1, n + 1)
    prof = bilinear(np.full((len(y_grid), n), x_line) + side * xi[None, :],
                    np.repeat(y_grid[:, None], n, axis=1))
    ray = xi * COT                                       # 射线深度 (n,)
    hit = prof <= ray[None, :]
    any_hit = hit.any(axis=1)
    k = hit.argmax(axis=1)
    rows = np.arange(len(y_grid))
    km = np.maximum(k - 1, 0)
    lo = xi[km]
    d_lo = ray[km] - prof[rows, km]
    d_hi = ray[k] - prof[rows, k]
    frac = np.clip(d_lo / np.where(d_hi - d_lo == 0, 1e-9, d_hi - d_lo), 0, 1)
    xi_hit = lo + frac * (xi[k] - lo)
    xi_hit = np.where(k == 0, np.maximum(frac * xi[0], 1e-3), xi_hit)
    return np.where(any_hit, xi_hit, xi_cap), ~any_hit


Y_STEP = 4.0
y_samples = np.arange(0.0, float(_ys[-1]) + Y_STEP / 2, Y_STEP)


def fixed_point(func, x0, iters=60, tol=1e-9):
    x = x0
    for _ in range(iters):
        xn = func(x)
        if abs(xn - x) < tol:
            return xn
        x = xn
    return x


def design_ns():
    """南北向测线设计：第 1 条西缘恰好覆盖 x=0，之后每步取最大间距。"""
    x1 = fixed_point(lambda x: float(np.min(swath_edges(x, y_samples, -1)[0])),
                     30.0)
    pos = [x1]
    while True:
        xi_p_cur = swath_edges(pos[-1], y_samples, +1)[0]

        def g(s):
            return float((xi_p_cur
                          + swath_edges(pos[-1] + s, y_samples, -1)[0]).min())

        s = fixed_point(g, float(xi_p_cur.min()), iters=40)
        pos.append(pos[-1] + s)
        if pos[-1] + swath_edges(pos[-1], y_samples, +1)[0].min() >= _xs[-1] - 1e-6:
            break
        if len(pos) > 800:
            raise RuntimeError('too many lines')
    return np.array(pos)


def metrics_ns(lines, y_step=Y_STEP):
    """三项指标 + 逐对重叠统计。"""
    n = len(lines)
    total_len = n * float(_ys[-1])
    ys = np.arange(0.0, float(_ys[-1]) + y_step / 2, y_step)
    edges_p = np.stack([swath_edges(x, ys, +1)[0] for x in lines])
    edges_m = np.stack([swath_edges(x, ys, -1)[0] for x in lines])
    left = lines[:, None] - edges_m
    right = lines[:, None] + edges_p

    # 漏测面积百分比：逐断面区间并集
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
    cov_frac = np.clip(cov_len / float(_xs[-1]), 0, 1)
    missed_pct = 100.0 * (1.0 - cov_frac.mean())

    # 重叠率超 20% 部分的总长度
    D_lines = np.stack([bilinear(np.full(len(ys), x), ys) for x in lines])
    W_deep = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]),
                                 0.0, THETA / 2)
    excess_len = 0.0
    per_pair = []
    for i in range(n - 1):
        s = lines[i + 1] - lines[i]
        eta = 1.0 - s / W_deep[i]          # 截面重叠率（较深一条的局部宽度）
        overlap_len = np.clip(np.minimum(right[i], right[i + 1])
                              - np.maximum(left[i], left[i + 1]), 0, None)
        mask = (eta > 0.20) & (overlap_len > 0)
        excess_len += float(np.sum(mask) * y_step)
        per_pair.append(dict(pair=i + 1, s=float(s),
                             eta_max=float(eta.max()),
                             eta_min=float(eta.min()),
                             excess_y=float(np.sum(mask) * y_step)))
    return dict(total_len=total_len, n=n, missed_pct=missed_pct,
                excess_len=excess_len, cov_frac_min=float(cov_frac.min()),
                pair_eta_max=max(p['eta_max'] for p in per_pair),
                per_pair=per_pair)


def run():
    t0 = time.time()
    print('== 主设计：南北向、条带恰好相接 ==', file=sys.stderr)
    lines = design_ns()
    n = len(lines)
    total_len = n * float(_ys[-1])
    m = metrics_ns(lines)
    m['runtime_s'] = time.time() - t0
    np.save('out/q4_lines.npy', lines)
    print(json.dumps(m, ensure_ascii=False, indent=1))
    return lines, m


if __name__ == '__main__':
    run()
