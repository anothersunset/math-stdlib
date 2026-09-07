# -*- coding: utf-8 -*-
"""把附件.xlsx 的水深网格导出为 out/ 下的 npy（在 code 目录下运行）。

附件格式：第1行表头；第2行为横向坐标（海里，由西向东，0~4，步长0.02）；
A列为表头，B列为纵向坐标（海里，由南向北，0~5，步长0.02）；
自第3行起为水深（米）。原始单元格以文本存储，需转 float。
"""
import numpy as np
import openpyxl

wb = openpyxl.load_workbook('out/附件.xlsx', read_only=True)
ws = wb['Sheet1']
rows = list(ws.iter_rows(values_only=True))

xs = np.array([float(v) for v in rows[1][2:] if v is not None])
ys, data = [], []
for r in rows[2:]:
    if r[1] is None:
        continue
    ys.append(float(r[1]))
    data.append([float(v) for v in r[2:2 + len(xs)]])
ys = np.array(ys)
Z = np.array(data)

print('x(海里):', xs.min(), '->', xs.max(), len(xs))
print('y(海里):', ys.min(), '->', ys.max(), len(ys))
print('水深(m): min %.2f  max %.2f  mean %.2f' % (Z.min(), Z.max(), Z.mean()))

np.save('out/xs.npy', xs)
np.save('out/ys.npy', np.array(ys))
np.save('out/Z.npy', Z)
print('saved out/xs.npy, out/ys.npy, out/Z.npy')
