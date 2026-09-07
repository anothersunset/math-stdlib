# -*- coding: utf-8 -*-
"""问题3：矩形海域（南北 2 海里 × 东西 4 海里）最短全覆盖测线设计

海底沿东西方向倾斜：西深东浅，D(x) = 110 - x*tan(a)（x 向东为正，单位 m）。
最优测线方向：沿等深线（南北向）。理由：水深只随 x 变化，南北向测线上水深
处处相同，条带宽度沿线均匀无浪费；任何倾斜都会使测线穿越变深/变浅方向，
条带沿线的“过剩宽度”增加，总长度变大（正文给出连续松弛下界予以证明）。

设计算法（贪心 + 逐点重叠率定义 eta(u)=1-s/W(D(u))）：
  1) 第 1 条测线放在东侧浅缘：其东缘恰好覆盖 x=+3704 边界；
  2) 由东向西依次布线，相邻间距 s_i 取约束允许的最大值，即重叠区浅端
     eta 恰为 10%：  s_i = 0.9 * W(D(R_{i+1}))，R_{i+1}=x_{i+1}+xi_s(D_{i+1})
     （浅端 W 最小 => eta 最小，故该约束是最紧的 10% 下界约束）；
  3) 直至最后一条测线的西缘覆盖 x=-3704 边界。
逐对校验：无漏测（条带相连）、重叠区逐点 eta 落在 [10%,20%]。
"""
import numpy as np
import geom

THETA, ALPHA, D0 = 120.0, 1.5, 110.0
PHI = THETA / 2
HALF_X = 2 * geom.NM     # 东西半宽 3704 m
LEN_Y = 2 * geom.NM      # 南北长 3704 m
TANA = np.tan(np.radians(ALPHA))

depth = lambda x: D0 - x * TANA                    # x 向东为正，西深东浅
xi_s = lambda D: geom.half_widths(D, np.radians(ALPHA), PHI)[0]  # 浅侧(+x)半宽
xi_d = lambda D: geom.half_widths(D, np.radians(ALPHA), PHI)[1]  # 深侧(-x)半宽
Wid = lambda D: xi_s(D) + xi_d(D)

# ---- 第 1 条测线：东缘恰好到达 x=+HALF_X --------------------------------
# x1 + xi_s(D(x1)) = HALF_X,  D(x1)=D0-x1*TANA  -> 线性方程
c_s = float(xi_s(1.0) )                            # xi_s 与 D 成正比的比例系数
x1 = (HALF_X - D0 * c_s) / (1 - TANA * c_s)
lines = [x1]

# ---- 由东向西贪心布线 ----------------------------------------------------
while lines[-1] - float(xi_d(depth(lines[-1]))) > -HALF_X:
    xi = lines[-1]
    s = 0.9 * float(Wid(depth(xi - 0.9 * float(Wid(depth(xi))))))  # 初值
    for _ in range(60):                            # 不动点迭代 s = 0.9*W(D(x_{i+1}+xi_s))
        xn = xi - s
        s_new = 0.9 * float(Wid(depth(xn + float(xi_s(depth(xn))))))
        if abs(s_new - s) < 1e-10:
            break
        s = s_new
    lines.append(xi - s)

lines = np.array(lines)
n = len(lines)
D_line = depth(lines)
W_line = Wid(D_line)
R_edge = lines + xi_s(D_line)                      # 各条带东缘（浅侧）
L_edge = lines - xi_d(D_line)                      # 各条带西缘（深侧）

# ---- 逐对校验 ------------------------------------------------------------
print(f'测线条数 n = {n}, 总长度 = {n * LEN_Y:.1f} m = {n * LEN_Y / geom.NM:.2f} 海里')
print(f'第一条: x={lines[0]:.2f} m, D={D_line[0]:.2f} m, W={W_line[0]:.2f} m')
print(f'最后一条: x={lines[-1]:.2f} m, D={D_line[-1]:.2f} m, W={W_line[-1]:.2f} m')
print(f'覆盖检验: 东缘最大 {R_edge[0]:.2f} (>= {HALF_X}), 西缘最小 {L_edge[-1]:.2f} (<= {-HALF_X})')

eta_lo, eta_hi, gaps = [], [], []
for i in range(n - 1):
    s = lines[i] - lines[i + 1]
    zone_lo = L_edge[i]                 # 重叠区西端（深，eta 最大处）
    zone_hi = R_edge[i + 1]             # 重叠区东端（浅，eta 最小处）
    eta_shallow = 1 - s / float(Wid(depth(zone_hi)))
    eta_deep = 1 - s / float(Wid(depth(zone_lo)))
    eta_lo.append(eta_shallow * 100)
    eta_hi.append(eta_deep * 100)
    gaps.append(zone_hi - zone_lo)      # 重叠区长度 >0 即无漏测
eta_lo = np.array(eta_lo); eta_hi = np.array(eta_hi); gaps = np.array(gaps)
print(f'重叠率浅端(最小): {eta_lo.min():.2f}% ~ {eta_lo.max():.2f}%  (应为10%)')
print(f'重叠率深端(最大): {eta_hi.min():.2f}% ~ {eta_hi.max():.2f}%  (应<=20%)')
print(f'相邻条带重叠区长度最小值 = {gaps.min():.3f} m (应>0，无漏测)')

# ---- 连续松弛下界 --------------------------------------------------------
xs = np.linspace(-HALF_X, HALF_X, 2000001)
n_star = np.trapezoid(1.0 / (0.9 * Wid(depth(xs))), xs)
print(f'连续松弛下界 n* = {n_star:.3f} 条, 设计条数/下界 = {n / n_star:.4f}')

here = os.path.dirname(os.path.abspath(__file__))
np.savez(os.path.join(here, 'out', 'q3_lines.npz'), lines=lines, depth=D_line,
         width=W_line, R_edge=R_edge, L_edge=L_edge, eta_lo=eta_lo,
         eta_hi=eta_hi, len_y=LEN_Y, half_x=HALF_X)

# ---- 测线位置表 ----------------------------------------------------------
print('\n i      x/m      间距/m     水深/m    覆盖宽度/m')
for i in range(n):
    s = f'{lines[i - 1] - lines[i]:9.2f}' if i > 0 else '        —'
    print(f'{i + 1:3d} {lines[i]:10.2f} {s} {D_line[i]:9.2f} {W_line[i]:10.2f}')
