# -*- coding: utf-8 -*-
"""问题4二维自适应分区的论文插图（在 code 目录下运行）"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

for fp in [r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\simsun.ttc']:
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
plt.rcParams.update({
    'font.sans-serif': ['SimHei', 'Microsoft YaHei', 'DejaVu Sans'],
    'axes.unicode_minus': False, 'font.size': 9.5})

import q4_design as Q

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'figures')
z = np.load('out/q4_2d_leaves.npz')
orient = z['orient']
bounds = z['bounds']

X, Y = np.meshgrid(Q._xs / 1000, Q._ys / 1000)
fig, ax = plt.subplots(figsize=(6.4, 6.9))
cf = ax.contourf(X, Y, Q._Z, levels=22, cmap='terrain_r')
cs = ax.contour(X, Y, Q._Z, levels=10, colors='k', linewidths=0.4)
ax.clabel(cs, fontsize=6.5, fmt='%.0f')
cb = fig.colorbar(cf, ax=ax, pad=0.02, fraction=0.046)
cb.set_label('水深/m', fontsize=9)
for i in range(len(orient)):
    o = str(orient[i])
    x0, x1, y0, y1 = bounds[i] / 1000.0
    lines = z[f'leaf_{i}'] / 1000.0
    color = 'navy' if o == 'NS' else 'darkcyan'
    for v in lines:
        if o == 'NS':
            ax.plot([v, v], [y0, y1], color=color, lw=0.7)
        else:
            ax.plot([x0, x1], [v, v], color=color, lw=0.7)
    ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                               ec='crimson', lw=1.1, ls='--'))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2, f'{i+1}({o})', color='crimson',
            fontsize=10, ha='center', va='center', fontweight='bold')
ax.set_xlabel('东西向距离/km（自西向东）')
ax.set_ylabel('南北向距离/km（自南向北）')
ax.set_title('问题4 二维自适应分区设计（8 区块、280 段，NS=南北向 EW=东西向）',
             fontsize=9.5)
fig.tight_layout()
fig.savefig(os.path.join(FIG, 'fig_q4_2d.pdf'), bbox_inches='tight')
fig.savefig(os.path.join(FIG, 'fig_q4_2d.png'), dpi=180, bbox_inches='tight')
print('saved fig_q4_2d')
