# -*- coding: utf-8 -*-
"""问题4进一步优化：二维自适应分区测线设计（在 code 目录下运行）

思想：六带方案是沿 y 的一维分区，带内 x 方向的深浅差异（如南带西浅东深）
仍迫使整带采用小间距。本脚本用贪心式递归二分：每步在所有叶区域中尝试
沿 x / 沿 y 中点分裂，子区各自独立选南北向或东西向布线（带内贪心、
处处相连的最大间距），取总长度收益最大的一次分裂；收益 <2% 或叶数
达到上限即停止。指标（总长度、漏测、超20%重叠总长）在全域上统一重算。
结果 JSON 打印到 stdout，分区保存到 out/q4_2d_leaves.npz。
"""
import json
import sys
import time
import numpy as np

import geom
import q4_design as Q

THETA = Q.THETA
PHI = Q.PHI
STEP_Y = 8.0          # 区域设计断面步长（搜索用）
CACHE = {}


def edges_ns(x_line, y_grid, side):
    return Q.swath_edges(x_line, y_grid, side)[0]


def edges_ew(y_line, x_grid, side):
    """东西向测线 y=y_line：各 x 断面上 side(+1/-1) 侧（±y）最外波束距离。"""
    x_grid = np.atleast_1d(np.asarray(x_grid, float))
    D0 = Q.bilinear(x_grid, np.full(len(x_grid), y_line))
    xi_cap = float((D0.max() + 40.0) * np.tan(PHI) + 60.0)
    n = int(np.ceil(xi_cap / Q.XI_STEP))
    xi = Q.XI_STEP * np.arange(1, n + 1)
    prof = Q.bilinear(np.repeat(x_grid[:, None], n, axis=1),
                      np.full((len(x_grid), n), y_line) + side * xi[None, :])
    ray = xi * Q.COT
    hit = prof <= ray[None, :]
    any_hit = hit.any(axis=1)
    k = hit.argmax(axis=1)
    rows = np.arange(len(x_grid))
    km = np.maximum(k - 1, 0)
    d_lo = ray[km] - prof[rows, km]
    d_hi = ray[k] - prof[rows, k]
    frac = np.clip(d_lo / np.where(d_hi - d_lo == 0, 1e-9, d_hi - d_lo), 0, 1)
    xi_hit = xi[km] + frac * (xi[k] - xi[km])
    xi_hit = np.where(k == 0, np.maximum(frac * xi[0], 1e-3), xi_hit)
    return np.where(any_hit, xi_hit, xi_cap), ~any_hit


def design_ns_region(x0, x1, y0, y1):
    """南北向测线（横跨 [y0,y1]），自西向东贪心，覆盖 [x0,x1]。"""
    yg = np.arange(y0, y1 + STEP_Y / 2, STEP_Y)
    key = ('ns', round(x0, 1), round(x1, 1), round(y0, 1), round(y1, 1))
    if key in CACHE:
        return CACHE[key]
    x1st = Q.fixed_point(
        lambda x: x0 + float(np.min(edges_ns(x, yg, -1))), x0 + 30.0)
    pos = [x1st]
    while True:
        cur = edges_ns(pos[-1], yg, +1)

        def g(s):
            return float((cur + edges_ns(pos[-1] + s, yg, -1)).min())

        s = Q.fixed_point(g, float(cur.min()), iters=40)
        pos.append(pos[-1] + s)
        if pos[-1] + edges_ns(pos[-1], yg, +1).min() >= x1 - 1e-6:
            break
        if len(pos) > 400:
            raise RuntimeError('too many ns lines')
    CACHE[key] = np.array(pos)
    return CACHE[key]


def design_ew_region(x0, x1, y0, y1):
    """东西向测线（横跨 [x0,x1]），自南向北贪心，覆盖 [y0,y1]。"""
    xg = np.arange(x0, x1 + STEP_Y / 2, STEP_Y)
    key = ('ew', round(x0, 1), round(x1, 1), round(y0, 1), round(y1, 1))
    if key in CACHE:
        return CACHE[key]
    y1st = Q.fixed_point(
        lambda y: y0 + float(np.min(edges_ew(y, xg, -1)[0])), y0 + 30.0)
    pos = [y1st]
    while True:
        cur = edges_ew(pos[-1], xg, +1)[0]

        def g(s):
            return float((cur + edges_ew(pos[-1] + s, xg, -1)[0]).min())

        s = Q.fixed_point(g, float(cur.min()), iters=40)
        pos.append(pos[-1] + s)
        if pos[-1] + edges_ew(pos[-1], xg, +1)[0].min() >= y1 - 1e-6:
            break
        if len(pos) > 400:
            raise RuntimeError('too many ew lines')
    CACHE[key] = np.array(pos)
    return CACHE[key]


def region_design(x0, x1, y0, y1):
    """区域两种取向中取较短者。返回 (orient, lines, length)。"""
    lns = design_ns_region(x0, x1, y0, y1)
    ln = len(lns) * (y1 - y0)
    lew = design_ew_region(x0, x1, y0, y1)
    le = len(lew) * (x1 - x0)
    if ln <= le:
        return 'NS', lns, ln
    return 'EW', lew, le


def partition(max_leaves=14, min_gain=0.02, verbose=True):
    X0, X1 = 0.0, float(Q._xs[-1])
    Y0, Y1 = 0.0, float(Q._ys[-1])
    leaves = [dict(x0=X0, x1=X1, y0=Y0, y1=Y1, **dict(zip(('o', 'l', 'L'),
              region_design(X0, X1, Y0, Y1))))]
    total = sum(lf['L'] for lf in leaves)
    while len(leaves) < max_leaves:
        best = None
        for i, lf in enumerate(leaves):
            wx, wy = lf['x1'] - lf['x0'], lf['y1'] - lf['y0']
            for axis in ('x', 'y'):
                span = wx if axis == 'x' else wy
                if span < 1800.0:
                    continue
                if axis == 'x':
                    xm = (lf['x0'] + lf['x1']) / 2
                    c = [dict(x0=lf['x0'], x1=xm, y0=lf['y0'], y1=lf['y1']),
                         dict(x0=xm, x1=lf['x1'], y0=lf['y0'], y1=lf['y1'])]
                else:
                    ym = (lf['y0'] + lf['y1']) / 2
                    c = [dict(x0=lf['x0'], x1=lf['x1'], y0=lf['y0'], y1=ym),
                         dict(x0=lf['x0'], x1=lf['x1'], y0=ym, y1=lf['y1'])]
                sub = 0.0
                for cc in c:
                    o, l, L = region_design(cc['x0'], cc['x1'], cc['y0'], cc['y1'])
                    sub += L
                gain = lf['L'] - sub
                if best is None or gain > best[0]:
                    best = (gain, i, axis, c)
        if best is None or best[0] < min_gain * total:
            break
        gain, i, axis, c = best
        newleaves = []
        for j, lf in enumerate(leaves):
            if j == i:
                for cc in c:
                    o, l, L = region_design(cc['x0'], cc['x1'], cc['y0'], cc['y1'])
                    newleaves.append(dict(x0=cc['x0'], x1=cc['x1'],
                                          y0=cc['y0'], y1=cc['y1'],
                                          o=o, l=l, L=L))
            else:
                newleaves.append(lf)
        leaves = newleaves
        total = sum(lf['L'] for lf in leaves)
        if verbose:
            print(f'leaf {len(leaves):2d}: split {axis} gain {gain/1000:.1f} km '
                  f'total {total/1000:.1f} km', file=sys.stderr)
    return leaves, total


def metrics(leaves, cell=10.0):
    xs_g = np.arange(0.0, float(Q._xs[-1]) + cell / 2, cell)
    ys_g = np.arange(0.0, float(Q._ys[-1]) + cell / 2, cell)
    M = np.zeros((len(ys_g), len(xs_g)), dtype=np.int16)
    excess = 0.0
    eta_max = 0.0
    min_gap = float('inf')
    for lf in leaves:
        if lf['o'] == 'NS':
            lines = lf['l']
            rows = np.where((ys_g >= lf['y0'] - 1e-9)
                            & (ys_g <= lf['y1'] + 1e-9))[0]
            ys = ys_g[rows]
            e_p = np.stack([edges_ns(x, ys, +1) for x in lines])
            e_m = np.stack([edges_ns(x, ys, -1) for x in lines])
            for j in range(len(lines)):
                i0 = np.searchsorted(xs_g, lines[j] - e_m[j], side='left')
                i1 = np.searchsorted(xs_g, lines[j] + e_p[j], side='right')
                for r in range(len(ys)):
                    M[rows[r], i0[r]:i1[r]] += 1
            Dl = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines])
            Wd = geom.coverage_width(np.maximum(Dl[:-1], Dl[1:]), 0.0, 60.0)
            for i in range(len(lines) - 1):
                s = lines[i + 1] - lines[i]
                eta = 1.0 - s / Wd[i]
                ol = np.clip(e_p[i] + e_m[i + 1] - s, 0, None)
                min_gap = min(min_gap, float(ol.min()))
                mask = (eta > 0.20) & (ol > 0)
                excess += float(np.sum(mask) * cell)
                eta_max = max(eta_max, float(eta.max()))
        else:
            lines = lf['l']
            cols = np.where((xs_g >= lf['x0'] - 1e-9)
                            & (xs_g <= lf['x1'] + 1e-9))[0]
            xs = xs_g[cols]
            e_p = np.stack([edges_ew(y, xs, +1)[0] for y in lines])
            e_m = np.stack([edges_ew(y, xs, -1)[0] for y in lines])
            for j in range(len(lines)):
                i0 = np.searchsorted(ys_g, lines[j] - e_m[j], side='left')
                i1 = np.searchsorted(ys_g, lines[j] + e_p[j], side='right')
                for c in range(len(xs)):
                    M[i0[c]:i1[c], cols[c]] += 1
            Dl = np.stack([Q.bilinear(xs, np.full(len(xs), y)) for y in lines])
            Wd = geom.coverage_width(np.maximum(Dl[:-1], Dl[1:]), 0.0, 60.0)
            for i in range(len(lines) - 1):
                s = lines[i + 1] - lines[i]
                eta = 1.0 - s / Wd[i]
                ol = np.clip(e_p[i] + e_m[i + 1] - s, 0, None)
                min_gap = min(min_gap, float(e_p[i].min() + e_m[i + 1].min() - s))
                mask = (eta > 0.20) & (ol > 0)
                excess += float(np.sum(mask) * cell)
                eta_max = max(eta_max, float(eta.max()))
    missed = 100.0 * float((M == 0).sum()) / M.size
    return dict(missed=missed, excess=excess, eta_max=eta_max,
                min_gap=min_gap, mult_mean=float(M.mean()))


if __name__ == '__main__':
    t0 = time.time()
    leaves, total = partition(max_leaves=16, min_gain=0.005)
    m = metrics(leaves)
    out = dict(n_leaves=len(leaves), total_len=total, **m,
               runtime=time.time() - t0,
               leaf_list=[dict(o=lf['o'], x0=lf['x0'], x1=lf['x1'],
                               y0=lf['y0'], y1=lf['y1'], n=len(lf['l']),
                               L=lf['L']) for lf in leaves])
    np.savez('out/q4_2d_leaves.npz',
             **{f'leaf_{i}': lf['l'] for i, lf in enumerate(leaves)},
             orient=np.array([lf['o'] for lf in leaves]),
             bounds=np.array([[lf['x0'], lf['x1'], lf['y0'], lf['y1']]
                              for lf in leaves], dtype=float))
    print(json.dumps(out, ensure_ascii=False, indent=1))
