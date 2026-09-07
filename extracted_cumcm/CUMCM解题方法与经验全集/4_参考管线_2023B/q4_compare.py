# -*- coding: utf-8 -*-
"""问题4：测线方向对比（在 code 目录下运行：python q4_compare.py）

对“南北向”与“东西向”两个候选方向分别用与主设计完全相同的贪心算法
（条带处处相连前提下的最大间距）求总长度。东西向通过转置地形复用同一实现。
结果以 JSON 打印到标准输出。
"""
import json
import sys
import numpy as np

import q4_design as Q

_nm = Q.NM


def greedy_generic(edge_minus_min_x1, x_limit, y_grid):
    """与 q4_design.design_ns 相同的贪心，独立成通用函数。"""
    x1 = Q.fixed_point(edge_minus_min_x1, 30.0)
    pos = [x1]
    while True:
        xi_p_cur = Q.swath_edges(pos[-1], y_grid, +1)[0]

        def g(s):
            return float((xi_p_cur
                          + Q.swath_edges(pos[-1] + s, y_grid, -1)[0]).min())

        s = Q.fixed_point(g, float(xi_p_cur.min()), iters=40)
        pos.append(pos[-1] + s)
        if pos[-1] + Q.swath_edges(pos[-1], y_grid, +1)[0].min() >= x_limit - 1e-6:
            break
        if len(pos) > 800:
            raise RuntimeError('too many lines')
    return np.array(pos)


def run():
    res = {}
    # 南北向（原地形）
    lines = greedy_generic(
        lambda x: float(np.min(Q.swath_edges(x, Q.y_samples, -1)[0])),
        float(Q._xs[-1]), Q.y_samples)
    res['南北向'] = dict(n=len(lines), total_len_m=len(lines) * float(Q._ys[-1]))

    # 东西向（转置地形：交换 x/y 与 Z 转置）
    xs_t, ys_t, Z_t = Q._ys.copy(), Q._xs.copy(), Q._Z.T.copy()
    Q._xs, Q._ys, Q._Z = xs_t, ys_t, Z_t
    y_grid = np.arange(0.0, float(Q._ys[-1]) + Q.Y_STEP / 2, Q.Y_STEP)
    lines2 = greedy_generic(
        lambda x: float(np.min(Q.swath_edges(x, y_grid, -1)[0])),
        float(Q._xs[-1]), y_grid)
    res['东西向'] = dict(n=len(lines2), total_len_m=len(lines2) * float(Q._ys[-1]))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    run()
    _ = _nm, sys
