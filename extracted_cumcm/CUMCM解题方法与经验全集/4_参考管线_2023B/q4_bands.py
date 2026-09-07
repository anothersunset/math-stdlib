# -*- coding: utf-8 -*-
"""问题4：南北分区（分带）测线设计与 K-权衡研究（在 code 目录下运行）

动机：全区统一南北向测线（60 条，555.6 km）中，西南浅水区迫使所有相邻
间距变小，而东南深水区条带很宽，造成大量超过 20% 的过剩重叠。
改进：把海域沿南北向分成若干条带，条带内独立执行同一贪心算法
（条带内处处相连的最大间距）。条带内水深范围小，间距与局部水深匹配，
过剩重叠减少、总长度缩短；代价是测线段数增多。

本脚本对不同分带数 K 与分界位置计算三项指标，输出 JSON 到标准输出。
"""
import json
import sys
import time
import numpy as np

import q4_design as Q
import geom

THETA = Q.THETA
NM = Q.NM


def design_band(ya, yb):
    """条带 [ya, yb] 内的南北向测线（贪心，条带内处处相连的最大间距）。"""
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


def metrics_bands(bands, y_step=Q.Y_STEP):
    """bands: list of (ya, yb)。返回三项指标与逐带统计。"""
    total_len = 0.0
    n_seg = 0
    band_info = []
    excess_len = 0.0
    cov_frac_min = 1.0
    eta_all_max = 0.0
    for (ya, yb) in bands:
        lines = design_band(ya, yb)
        k = len(lines)
        span = yb - ya
        total_len += k * span
        n_seg += k
        ys = np.arange(ya, yb + y_step / 2, y_step)
        e_p = np.stack([Q.swath_edges(x, ys, +1)[0] for x in lines])
        e_m = np.stack([Q.swath_edges(x, ys, -1)[0] for x in lines])
        left = lines[:, None] - e_m
        right = lines[:, None] + e_p
        # 覆盖率（本条带内）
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
        cov_frac_min = min(cov_frac_min, float(cov_frac.min()))
        # 过剩重叠
        D_lines = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines])
        W_deep = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]),
                                     0.0, THETA / 2)
        for i in range(len(lines) - 1):
            s = lines[i + 1] - lines[i]
            eta = 1.0 - s / W_deep[i]
            ol = np.clip(np.minimum(right[i], right[i + 1])
                         - np.maximum(left[i], left[i + 1]), 0, None)
            mask = (eta > 0.20) & (ol > 0)
            excess_len += float(np.sum(mask) * y_step)
            eta_all_max = max(eta_all_max, float(eta.max()))
        band_info.append(dict(ya=float(ya), yb=float(yb), n=k,
                              cov_frac_min=float(cov_frac.min())))
    missed = 100.0 * (1.0 - 0.0)  # 由 cov_frac_min 汇总，逐带均为 1 则为 0
    # 精确漏测：各带覆盖率均值按带宽加权
    cov_mean = 0.0
    ytot = sum(yb - ya for ya, yb in bands)
    for info, (ya, yb) in zip(band_info, bands):
        pass
    return dict(total_len=total_len, n_seg=n_seg, excess_len=excess_len,
                cov_frac_min=cov_frac_min, eta_max=eta_all_max,
                bands=band_info)


def run():
    t0 = time.time()
    y_max = float(Q._ys[-1])
    study = []
    configs = {
        'K=1 全区统一': [0.0],
        'K=2 均分': [0.0, y_max / 2],
        'K=3 均分': [0.0, y_max / 3, 2 * y_max / 3],
        'K=3 地形分界': [0.0, 3600.0, 6500.0],
        'K=4 地形分界': [0.0, 1900.0, 3700.0, 6500.0],
        'K=6 地形分界': [0.0, 1700.0, 3400.0, 5100.0, 6800.0, 8200.0],
    }
    for name, splits in configs.items():
        bands = list(zip(splits, splits[1:] + [y_max]))
        m = metrics_bands(bands)
        m['name'] = name
        study.append(m)
        print(f"{name}: 段数={m['n_seg']:4d} 总长={m['total_len']/1000:8.1f} km "
              f"超20%长={m['excess_len']/1000:8.1f} km "
              f"最大eta={m['eta_max']*100:5.1f}% 覆盖最小={m['cov_frac_min']:.6f}",
              file=sys.stderr)
    print(json.dumps(study, ensure_ascii=False, indent=1))
    print(f'用时 {time.time() - t0:.1f}s', file=sys.stderr)


if __name__ == '__main__':
    run()
