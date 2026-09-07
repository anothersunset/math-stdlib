# -*- coding: utf-8 -*-
"""问题1：坡度剖面上多波束测深的覆盖宽度与相邻条带重叠率

模型（见 geom.py 推导）：
  D(x) = 70 - x*tan(alpha)                       （+x 为坡度上升/变浅方向，与题图7一致）
  W(x) = D(x) * cos(a) * sin(p) * [1/cos(p-a) + 1/cos(p+a)]
  eta(x) = 1 - d / W(x)，d = 200 m（与前一条测线的间距），eta<0 表示漏测
计算表1全部位置并写入 result1.xlsx。
"""
import os
import numpy as np
import openpyxl

import geom

THETA = 120.0     # 开角
ALPHA = 1.5       # 坡度
D0 = 70.0         # 中心点水深
D_LINE = 200.0    # 相邻测线间距

dist = np.array([-800, -600, -400, -200, 0, 200, 400, 600, 800], float)
depth = D0 - dist * np.tan(np.radians(ALPHA))
W = geom.coverage_width(depth, np.radians(ALPHA), THETA / 2)
eta = 1.0 - D_LINE / W          # 与前一条测线（相距 200 m）的重叠率
eta[0] = np.nan                 # 第一条没有“前一条”

print('k = W/D =', geom.width_coefficient(ALPHA, THETA))
for x, d, w, e in zip(dist, depth, W, eta):
    print(f'x={x:6.0f}  D={d:8.4f}  W={w:9.4f}  eta={"—" if np.isnan(e) else f"{e*100:8.4f}%"}')

# 写入 result1.xlsx（保留原格式）
here = os.path.dirname(os.path.abspath(__file__))
wb = openpyxl.load_workbook(os.path.join(here, 'out', 'result1.xlsx'))
ws = wb.active
for j, x in enumerate(dist):                     # 列 B..J 对应 -800..800
    col = 2 + j
    ws.cell(row=2, column=col, value=round(float(depth[j]), 4))
    ws.cell(row=3, column=col, value=round(float(W[j]), 4))
    if j > 0:
        ws.cell(row=4, column=col, value=round(float(eta[j]) * 100, 4))
wb.save(os.path.join(here, 'out', 'result1.xlsx'))
print('result1.xlsx written.')
