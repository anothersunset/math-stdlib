# -*- coding: utf-8 -*-
"""问题2：任意测线方向的多波束覆盖宽度

测线方向与坡面法向水平投影的夹角为 beta。坡面法向（指向上方）的水平投影
指向下坡（变深）方向，故沿测线航行 s 米后水深
    D(s) = D0 + s * tan(alpha) * cos(beta)        （beta=0 即顺坡而下，变深最快）
垂直于测线的横剖面上，海底视坡度 gamma 满足
    tan(gamma) = tan(alpha) * |sin(beta)|         （beta=90° 即沿等深线，横坡最陡）
覆盖宽度
    W(s,beta) = D(s) * cos(gamma) * sin(p) * [1/cos(p-gamma) + 1/cos(p+gamma)]
计算表2全部位置并写入 result2.xlsx。
"""
import os
import numpy as np
import openpyxl

import geom

THETA = 120.0
ALPHA = 1.5
D0 = 120.0
NM = geom.NM

dist_nm = np.array([0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1])
betas = np.array([0, 45, 90, 135, 180, 225, 270, 315])

s_m = dist_nm * NM                                # 海里 -> 米
W = np.zeros((len(betas), len(dist_nm)))
for i, b in enumerate(betas):
    br = np.radians(b)
    D = D0 + s_m * np.tan(np.radians(ALPHA)) * np.cos(br)      # 沿线水深
    gamma = np.arctan(np.tan(np.radians(ALPHA)) * abs(np.sin(br)))  # 横剖面视坡度
    W[i] = geom.coverage_width(D, gamma, THETA / 2)

hdr = 'beta\\s(nm) ' + ''.join(f'{d:>9.1f}' for d in dist_nm)
print(hdr)
for i, b in enumerate(betas):
    print(f'{b:>9d}   ' + ''.join(f'{w:9.2f}' for w in W[i]))

here = os.path.dirname(os.path.abspath(__file__))
wb = openpyxl.load_workbook(os.path.join(here, 'out', 'result2.xlsx'))
ws = wb.active
for i, b in enumerate(betas):                    # 行 3..10 对应 beta=0..315
    r = 3 + i
    for j in range(len(dist_nm)):                # 列 C..J 对应 0..2.1 海里
        ws.cell(row=r, column=3 + j, value=round(float(W[i, j]), 4))
wb.save(os.path.join(here, 'out', 'result2.xlsx'))
print('result2.xlsx written.')
