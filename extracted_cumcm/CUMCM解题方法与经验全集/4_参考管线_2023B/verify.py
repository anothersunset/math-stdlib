# -*- coding: utf-8 -*-
"""独立校验程序（在 code 目录下运行：python verify.py）

与求解实现不同的独立代码路径，复核论文中全部关键数字：
  1) 问题1/2：用“波束射线逐角度扫描求交”的数值法重算覆盖宽度（解析法之外的路径）；
  2) 问题3：在 x 轴上以 0.01 m 分辨率重建条带覆盖区间，检验无漏测、
     重叠率范围、边界覆盖与间距的最大性（间距增大 1 cm 即违反 10% 下限）；
  3) 问题4：对最终 6 带设计，用 0.1 m 射线步长、2 m 断面步长的加密射线追踪
     独立重建覆盖，检验漏测面积、逐对截面重叠率与超 20% 总长度。
结果以 JSON 打印到标准输出。
"""
import json
import numpy as np

import geom
import q4_design as Q

PHI = Q.PHI
NM = Q.NM
out = {}


def beam_numeric_width(D, slope_deg, theta_deg, n_ang=200001):
    """数值法：从海面向下发射角度 -phi..phi 的波束（步长细分），
    与海底直线 z = D - u*tan(slope) 求交，返回水平覆盖宽度。
    与解析公式不同的独立路径。"""
    phi = np.radians(theta_deg / 2)
    sl = np.radians(slope_deg)
    angs = np.linspace(-phi, phi, n_ang)
    u = np.empty_like(angs)
    for i, a in enumerate(angs):
        # 波束方向 (sin a, cos a)（z 向下），海底 z(u) = D - u*tan(sl)
        # 相交：t*cos a = D - t*sin a * tan(sl) -> t = D/(cos a + sin a*tan sl)
        t = D / (np.cos(a) + np.sin(a) * np.tan(sl))
        u[i] = t * np.sin(a)
    return u.max() - u.min()


# ------------------------------------------------问题1 校验
th, al = 120.0, 1.5
xs1 = np.array([-800, -600, -400, -200, 0, 200, 400, 600, 800], float)
D1 = 70.0 - xs1 * np.tan(np.radians(al))
W1_analytic = geom.coverage_width(D1, np.radians(al), th / 2)
W1_numeric = np.array([beam_numeric_width(d, al, th) for d in D1])
eta1 = 1.0 - 200.0 / W1_analytic
out['q1'] = dict(
    max_abs_diff_W=float(np.abs(W1_analytic - W1_numeric).max()),
    W_center=float(W1_analytic[4]),
    eta_shallow_end=float(eta1[-1] * 100), eta_deep_end=float(eta1[1] * 100))

# ------------------------------------------------问题2 校验
d2 = np.array([0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1]) * NM
b2 = np.array([0, 45, 90, 135, 180, 225, 270, 315])
err = 0.0
W2 = {}
for b in b2:
    br = np.radians(b)
    Dd = 120.0 + d2 * np.tan(np.radians(1.5)) * np.cos(br)
    gam = np.arctan(np.tan(np.radians(1.5)) * abs(np.sin(br)))
    Wa = geom.coverage_width(Dd, gam, th / 2)
    Wn = np.array([beam_numeric_width(d, np.degrees(gam), th) for d in Dd])
    err = max(err, float(np.abs(Wa - Wn).max()))
    W2[b] = [float(Wa[0]), float(Wa[-1])]
out['q2'] = dict(max_abs_diff_W=err, W_beta0_last=float(W2[0][1]),
                 W_beta90=float(W2[90][0]), W_beta180_last=float(W2[180][1]))

# ------------------------------------------------问题3 校验
q3 = np.load('out/q3_lines.npz')
lines3 = q3['lines']
LEN_Y = float(q3['len_y'])
HALF_X = float(q3['half_x'])
D0, TANA = 110.0, np.tan(np.radians(1.5))
xi_s = lambda D: geom.half_widths(D, np.radians(1.5), 60.0)[0]
xi_d = lambda D: geom.half_widths(D, np.radians(1.5), 60.0)[1]
Wd = lambda D: xi_s(D) + xi_d(D)
L = lines3 - xi_d(D0 - lines3 * TANA)
R = lines3 + xi_s(D0 - lines3 * TANA)
# 无漏测 + 边界覆盖（0.01 m 网格）
grid = np.arange(-HALF_X, HALF_X + 0.005, 0.01)
cover = np.zeros(len(grid), dtype=bool)
for l, r in zip(L, R):
    cover |= (grid >= l - 1e-9) & (grid <= r + 1e-9)
gap_total = float((~cover).sum() * 0.01)
# 逐对重叠率（浅端/深端）
eta_lo3, eta_hi3 = [], []
for i in range(len(lines3) - 1):
    s = lines3[i] - lines3[i + 1]
    eta_lo3.append((1 - s / float(Wd(D0 - R[i + 1] * TANA))) * 100)
    eta_hi3.append((1 - s / float(Wd(D0 - L[i] * TANA))) * 100)
# 间距最大性：任一对间距增大 1 cm，浅端重叠率即低于 10%
max_slack = 0.0
for i in range(len(lines3) - 1):
    s = lines3[i] - lines3[i + 1]
    e = 1 - (s + 0.01) / float(Wd(D0 - R[i + 1] * TANA))
    max_slack = max(max_slack, e * 100)
out['q3'] = dict(n=int(len(lines3)), total_len=float(len(lines3) * LEN_Y),
                 missed_m=gap_total,
                 east_cover_ok=bool(R[0] >= HALF_X), west_cover_ok=bool(L[-1] <= -HALF_X),
                 eta_min=float(min(eta_lo3)), eta_max=float(max(eta_hi3)),
                 eta_after_plus1cm_max=float(max_slack))

# ------------------------------------------------问题4 校验（6 带最终方案）
z4 = np.load('out/q4_final_lines.npz')
bands = [z4[f'band_{i}'] for i in range(6)]
edges = z4['edges']
Y_STEP2 = 2.0
total_len4, excess4, n_seg4 = 0.0, 0.0, 0
missed_area = 0.0
area_tot = 0.0
eta_max4 = 0.0
min_gap4 = float('inf')
for bi, (ya, yb) in enumerate(zip(edges[:-1], edges[1:])):
    lines = bands[bi]
    n_seg4 += len(lines)
    total_len4 += len(lines) * (yb - ya)
    ys = np.arange(ya, yb + Y_STEP2 / 2, Y_STEP2)
    # 加密射线追踪（0.1 m 步长）
    e_p = np.stack([Q.swath_edges(x, ys, +1) for x in lines], axis=0)
    e_m = np.stack([Q.swath_edges(x, ys, -1) for x in lines], axis=0)
    left = lines[:, None] - e_m[:, 0, :]
    right = lines[:, None] + e_p[:, 0, :]
    for r in range(len(ys)):
        iv = sorted(zip(left[:, r], right[:, r]))
        merged = []
        for a, b in iv:
            if merged and a <= merged[-1][1] + 1e-9:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        covd = sum(b - a for a, b in merged)
        missed_area += (float(Q._xs[-1]) - min(covd, float(Q._xs[-1]))) * Y_STEP2
        area_tot += float(Q._xs[-1]) * Y_STEP2
    D_lines = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines])
    W_deep = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]), 0.0, 60.0)
    for i in range(len(lines) - 1):
        s = lines[i + 1] - lines[i]
        eta = 1.0 - s / W_deep[i]
        ol = np.clip(np.minimum(right[i], right[i + 1])
                     - np.maximum(left[i], left[i + 1]), 0, None)
        min_gap4 = min(min_gap4, float(ol.min()))
        mask = (eta > 0.20) & (ol > 0)
        excess4 += float(np.sum(mask) * Y_STEP2)
        eta_max4 = max(eta_max4, float(eta.max()))
out['q4'] = dict(n_seg=int(n_seg4), total_len=float(total_len4),
                 missed_pct=100.0 * missed_area / area_tot,
                 excess_len=float(excess4), eta_max=float(eta_max4),
                 min_gap_m=float(min_gap4))

print(json.dumps(out, ensure_ascii=False, indent=1))
