# -*- coding: utf-8 -*-
"""生成论文全部插图（在 code 目录下运行：python make_figures.py -> figures/*.pdf）"""
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, FancyArrowPatch, Rectangle
import matplotlib.font_manager as fm

import geom
import q4_design as Q

# ---- 中文字体 ----
for fp in [r'C:\Windows\Fonts\simhei.ttf', r'C:\Windows\Fonts\simsun.ttc']:
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
plt.rcParams.update({
    'font.sans-serif': ['SimHei', 'Microsoft YaHei', 'DejaVu Sans'],
    'font.family': 'sans-serif',
    'axes.unicode_minus': False,
    'font.size': 9.5,
    'figure.dpi': 110,
})

FIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'figures')
os.makedirs(FIG, exist_ok=True)
NM = geom.NM


def savefig(fig, name):
    fig.savefig(os.path.join(FIG, name + '.pdf'), bbox_inches='tight')
    fig.savefig(os.path.join(FIG, name + '.png'), dpi=180, bbox_inches='tight')
    plt.close(fig)
    print('saved', name)


# =============================================== 1. 几何示意图
def fig_schematic():
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6))
    # --- (a) 横剖面：海底向右抬升（浅） ---
    ax = axes[0]
    a = np.radians(1.5)
    D0 = 70.0
    OFF = 0.0                      # 把海面画在 z=0，深度向下为正（y 轴反转）
    ax.axhline(0, color='steelblue', lw=1.3)
    ax.text(-255, -14, '海面', color='steelblue', fontsize=9)
    u = np.linspace(-250, 250, 2)
    ax.plot(u, D0 - u * np.tan(a), color='sienna', lw=2.0)          # 海底
    ax.plot([0], [0], marker='v', color='k', ms=9)                  # 换能器
    phi = np.radians(60)
    for aa in [-phi, phi]:
        t = D0 / (np.cos(aa) + np.sin(aa) * np.tan(a))
        ax.plot([0, t * np.sin(aa)], [0, t * np.cos(aa)], color='gray', lw=1.0)
        ax.plot([t * np.sin(aa)], [t * np.cos(aa)], 'o', color='crimson', ms=3.5)
    ax.plot([0, 0], [0, D0], ls='--', color='k', lw=0.9)            # 垂线
    ax.annotate('', xy=(-30, D0), xytext=(-30, 0),
                arrowprops=dict(arrowstyle='<->', color='k', lw=1.0))
    ax.text(-40, D0 / 2, '$D$', fontsize=12, ha='right')
    tL = D0 / (np.cos(-phi) + np.sin(-phi) * np.tan(a))
    tR = D0 / (np.cos(phi) + np.sin(phi) * np.tan(a))
    uL, uR = tL * np.sin(-phi), tR * np.sin(phi)
    ax.annotate('', xy=(uL, D0 - uL * np.tan(a) + 24),
                xytext=(uR, D0 - uR * np.tan(a) + 24),
                arrowprops=dict(arrowstyle='<->', color='crimson', lw=1.4))
    ax.text((uL + uR) / 2, D0 + 30, '覆盖宽度 $W$', color='crimson',
            fontsize=10.5, ha='center')
    ax.text(uR + 12, D0 - uR * np.tan(a) - 8, '浅侧', fontsize=9, color='dimgray')
    ax.text(uL - 12, D0 - uL * np.tan(a) - 8, '深侧', fontsize=9,
            color='dimgray', ha='right')
    # theta 弧
    th = np.linspace(-phi, phi, 40)
    r = 34
    ax.plot(r * np.sin(th), r * np.cos(th), color='k', lw=0.8)
    ax.text(30, 30, r'$\theta$', fontsize=12)
    # alpha 弧（左端水平参考线与海底夹角）
    xA = -210
    zA = D0 + 210 * np.tan(a)
    ax.plot([xA - 60, xA + 40], [zA, zA], ls='--', color='gray', lw=0.8)
    th2 = np.linspace(np.pi, np.pi + a, 30)
    r2 = 60
    ax.plot(xA + r2 * np.cos(th2), zA + r2 * np.sin(th2) * -1, color='k', lw=0.8)
    ax.text(xA - 34, zA - 12, r'$\alpha$', fontsize=12)
    ax.set_xlim(-262, 262); ax.set_ylim(122, -14)
    ax.set_title('(a) 垂直于测线的横剖面', fontsize=10)
    ax.axis('off')
    # --- (b) 平面：beta 的定义（等深线竖直，深处向左） ---
    ax = axes[1]
    for xx in np.linspace(-150, 150, 11):     # 等深线（南北走向，竖直）
        ax.plot([xx, xx], [-115, 115], color='sienna', lw=0.9, alpha=0.5)
    ax.annotate('', xy=(-120, 0), xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color='purple', lw=1.8))
    ax.text(-60, -26, '坡面法向水平投影\n（指向深处）', fontsize=8.5,
            color='purple', ha='center')
    bta = np.radians(60)
    ax.annotate('', xy=(85 * np.cos(bta), 85 * np.sin(bta)), xytext=(0, 0),
                arrowprops=dict(arrowstyle='-|>', color='teal', lw=1.8))
    ax.text(96 * np.cos(bta), 96 * np.sin(bta), '测线方向', fontsize=9,
            color='teal', ha='center')
    th = np.linspace(0, bta, 50)
    ax.plot(36 * np.cos(th), 36 * np.sin(th), color='k', lw=0.9)
    ax.text(44 * np.cos(bta / 2), 44 * np.sin(bta / 2), r'$\beta$', fontsize=13)
    ax.annotate('', xy=(-120, -95), xytext=(-60, -95),
                arrowprops=dict(arrowstyle='-|>', color='sienna', lw=1.2))
    ax.text(-90, -108, '水深增大', fontsize=8, color='sienna', ha='center')
    ax.text(60, -95, '等深线', fontsize=8, color='sienna')
    ax.set_xlim(-170, 170); ax.set_ylim(-125, 115)
    ax.set_aspect('equal')
    ax.set_title('(b) 平面图：测线方向与法向投影夹角', fontsize=10)
    ax.axis('off')
    savefig(fig, 'fig_schematic')


# =============================================== 2. 问题1
def fig_q1():
    al = np.radians(1.5)
    x = np.linspace(-800, 800, 401)
    D = 70.0 - x * np.tan(al)
    W = geom.coverage_width(D, al, 60.0)
    eta = 1.0 - 200.0 / W
    fig, ax = plt.subplots(figsize=(6.4, 3.2))
    ax.plot(x, W, color='teal', lw=1.6, label='覆盖宽度 $W$/m')
    ax2 = ax.twinx()
    ax2.plot(x, eta * 100, color='crimson', lw=1.6, ls='--', label='重叠率 $\\eta$/%')
    ax2.axhline(0, color='gray', lw=0.7, ls=':')
    ax2.fill_between(x, 0, eta * 100, where=eta < 0, color='crimson', alpha=0.15)
    ax2.text(430, -13, '漏测区（$\\eta<0$）', color='crimson', fontsize=9)
    ax.set_xlabel('测线距中心点处的距离 $x$/m')
    ax.set_ylabel('覆盖宽度 $W$/m', color='teal')
    ax2.set_ylabel('重叠率 $\\eta$/%', color='crimson')
    ax.tick_params(axis='y', colors='teal'); ax2.tick_params(axis='y', colors='crimson')
    h1, l1 = ax.get_legend_handles_labels(); h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc='upper right', fontsize=9, framealpha=0.9)
    ax.set_title('问题1：覆盖宽度与重叠率随位置的变化（$d=200$ m）', fontsize=10)
    fig.tight_layout()
    savefig(fig, 'fig_q1')


# =============================================== 3. 问题2
def fig_q2():
    al = 1.5
    s = np.linspace(0, 2.1, 141) * NM
    betas = [0, 45, 90, 135, 180, 225, 270, 315]
    cmap = plt.get_cmap('twilight')
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    for i, b in enumerate(betas):
        br = np.radians(b)
        D = 120.0 + s * np.tan(np.radians(al)) * np.cos(br)
        gam = np.arctan(np.tan(np.radians(al)) * abs(np.sin(br)))
        W = geom.coverage_width(D, gam, 60.0)
        ax.plot(s / NM, W, lw=1.4, color=cmap(i / 7), label=f'$\\beta$={b}°')
    ax.set_xlabel('测量船距海域中心点处的距离 $s$/海里')
    ax.set_ylabel('覆盖宽度 $W$/m')
    ax.legend(ncol=4, fontsize=8.5, loc='upper center', framealpha=0.9)
    ax.set_title('问题2：覆盖宽度随测线方向夹角 $\\beta$ 与距离的变化', fontsize=10)
    ax.set_xlim(0, 2.1)
    fig.tight_layout()
    savefig(fig, 'fig_q2')


# =============================================== 4. 问题3 设计图
def fig_q3():
    z = np.load('out/q3_lines.npz')
    lines, D_line, W_line = z['lines'], z['depth'], z['width']
    L, R = z['L_edge'], z['R_edge']
    HALF_X, LEN_Y = float(z['half_x']), float(z['len_y'])
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(9.6, 3.3),
                                  gridspec_kw=dict(width_ratios=[1.55, 1]))
    for i in range(len(lines)):
        ax.axvspan(L[i], R[i], color='steelblue', alpha=0.30, lw=0)
        ax.axvline(lines[i], color='navy', lw=0.8)
    ax.axvline(HALF_X, color='crimson', lw=1.0, ls=':')
    ax.axvline(-HALF_X, color='crimson', lw=1.0, ls=':')
    ax.set_xlabel('测线位置 $x$/m（向东为正）')
    ax.set_ylabel('南北向距离/m')
    ax.set_xlim(-HALF_X - 160, HALF_X + 160)
    ax.set_ylim(0, LEN_Y)
    ax.set_title('(a) 测线布置（34 条，条带为半透明带）', fontsize=10)
    # 局部放大：东侧浅水端前 6 条
    axins = ax.inset_axes([0.585, 0.12, 0.395, 0.44])
    for i in range(6):
        axins.axvspan(L[i], R[i], color='steelblue', alpha=0.30, lw=0)
        axins.axvline(lines[i], color='navy', lw=0.8)
    axins.set_xlim(3560, 3748)
    axins.set_ylim(0, LEN_Y)
    axins.set_title('东侧浅水端放大', fontsize=10)
    axins.tick_params(labelsize=9)
    # (b) 间距与宽度
    s = -np.diff(lines)
    xmid = (lines[:-1] + lines[1:]) / 2
    ax2.plot(xmid, s, 'o-', ms=3, lw=1.2, color='darkorange', label='相邻测线间距 $s_i$')
    ax2.plot(lines, W_line, 's-', ms=3, lw=1.2, color='teal', label='条带宽度 $W_i$')
    ax2.set_xlabel('测线位置 $x$/m')
    ax2.set_ylabel('距离/m')
    ax2.legend(fontsize=9)
    ax2.set_title('(b) 间距与条带宽度', fontsize=10)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    savefig(fig, 'fig_q3')


# =============================================== 5. 问题4：设计图
def fig_q4_design():
    z = np.load('out/q4_final_lines.npz')
    edges = z['edges']
    X, Y = np.meshgrid(Q._xs / 1000, Q._ys / 1000)
    fig, ax = plt.subplots(figsize=(6.2, 6.8))
    cf = ax.contourf(X, Y, Q._Z, levels=22, cmap='terrain_r')
    cs = ax.contour(X, Y, Q._Z, levels=10, colors='k', linewidths=0.4)
    ax.clabel(cs, fontsize=6.5, fmt='%.0f')
    cb = fig.colorbar(cf, ax=ax, pad=0.02, fraction=0.046)
    cb.set_label('水深/m', fontsize=9)
    colors = plt.get_cmap('tab10')
    for bi in range(6):
        lines = z[f'band_{bi}']
        ya, yb = edges[bi] / 1000, edges[bi + 1] / 1000
        for x in lines:
            ax.plot([x / 1000, x / 1000], [ya, yb], color=colors(bi), lw=0.7)
        if bi > 0:
            ax.axhline(ya, color='r', ls='--', lw=0.9, alpha=0.7)
    ax.set_xlabel('东西向距离/km（自西向东）')
    ax.set_ylabel('南北向距离/km（自南向北）')
    ax.set_title('问题4 最终方案：6 带分区测线设计（277 段）', fontsize=10)
    fig.tight_layout()
    savefig(fig, 'fig_q4_design')


# =============================================== 6. 问题4：覆盖次数图
def fig_q4_multiplicity():
    z = np.load('out/q4_final_lines.npz')
    edges = z['edges']
    cell = 10.0
    xs_g = np.arange(0.0, float(Q._xs[-1]) + cell / 2, cell)
    ys_g = np.arange(0.0, float(Q._ys[-1]) + cell / 2, cell)
    M = np.zeros((len(ys_g), len(xs_g)), dtype=np.int16)
    for bi in range(6):
        lines = z[f'band_{bi}']
        ya, yb = edges[bi], edges[bi + 1]
        rows = np.where((ys_g >= ya - 1e-9) & (ys_g <= yb + 1e-9))[0]
        ys = ys_g[rows]
        e_p = np.stack([Q.swath_edges(x, ys, +1)[0] for x in lines])
        e_m = np.stack([Q.swath_edges(x, ys, -1)[0] for x in lines])
        for j in range(len(lines)):
            i0 = np.searchsorted(xs_g, lines[j] - e_m[j], side='left')
            i1 = np.searchsorted(xs_g, lines[j] + e_p[j], side='right')
            for r in range(len(ys)):
                M[rows[r], i0[r]:i1[r]] += 1
    fig, ax = plt.subplots(figsize=(6.2, 6.8))
    cmap = matplotlib.colors.ListedColormap(
        ['#fff5f0', '#c6dbef', '#9ecae1', '#6baed6', '#3182bd', '#08519c'])
    Mx = np.minimum(M, 5)
    im = ax.imshow(Mx, origin='lower', cmap=cmap, vmin=0, vmax=5,
                   extent=[0, Q._xs[-1] / 1000, 0, Q._ys[-1] / 1000], aspect='equal')
    for e in edges[1:-1]:
        ax.axhline(e / 1000, color='r', ls='--', lw=0.9, alpha=0.7)
    cb = fig.colorbar(im, ax=ax, ticks=[0, 1, 2, 3, 4, 5], pad=0.02, fraction=0.046)
    cb.ax.set_yticklabels(['0（漏测）', '1 次', '2 次', '3 次', '4 次', '≥5 次'],
                          fontsize=8.5)
    ax.set_xlabel('东西向距离/km')
    ax.set_ylabel('南北向距离/km')
    ax.set_title('问题4 覆盖次数分布（分辨率 10 m）', fontsize=10)
    fig.tight_layout()
    savefig(fig, 'fig_q4_multiplicity')


# =============================================== 7. 问题4：K 权衡
def fig_q4_frontier():
    d = __import__('json').load(open('out/q4_bands.json', encoding='utf-8'))
    names = [m['name'].split()[0] for m in d]
    ks = [m['n_seg'] for m in d]
    tl = [m['total_len'] / 1000 for m in d]
    ex = [m['excess_len'] / 1000 for m in d]
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    ax.plot(ks, tl, 'o-', color='teal', lw=1.5, label='测线总长度/km')
    ax.plot(ks, ex, 's--', color='crimson', lw=1.5, label='重叠率超20%部分总长度/km')
    # K=3 的两个方案数值接近，标签左右错开避让
    tl_off = [(0, 8), (0, 8), (-20, 6), (14, 6), (0, 8), (0, 8)]
    ex_off = [(0, -14), (0, -14), (-20, -12), (14, -14), (0, -14), (0, -14)]
    for k, a, b, oa, ob in zip(ks, tl, ex, tl_off, ex_off):
        ax.annotate(f'{a:.0f}', (k, a), textcoords='offset points', xytext=oa,
                    fontsize=8.5, ha='center', color='teal')
        ax.annotate(f'{b:.0f}', (k, b), textcoords='offset points', xytext=ob,
                    fontsize=8.5, ha='center', color='crimson')
    ax.set_xlabel('测线段数（随分带数 $K$ 增多）')
    ax.set_ylabel('长度/km')
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    ax.set_title('问题4：分带数增大时总长度与过剩重叠的权衡', fontsize=10)
    fig.tight_layout()
    savefig(fig, 'fig_q4_frontier')


# =============================================== 8. 流程图
def fig_flow():
    fig, ax = plt.subplots(figsize=(8.6, 2.9))
    ax.axis('off')
    boxes = [
        (0.5, '几何建模\n半宽 $\\xi_\\pm$、宽度 $W$'),
        (2.4, '问题1\n倾斜剖面\n$W$、$\\eta$ 模型'),
        (4.3, '问题2\n任意方向\n$W(s,\\beta)$'),
        (6.2, '问题3\n矩形海域\n贪心最优布线'),
        (8.1, '问题4\n真实地形\n射线追踪+分区贪心'),
    ]
    for x, t in boxes:
        ax.add_patch(Rectangle((x - 0.85, 0.8), 1.7, 1.2, fc='#e8f0fe',
                               ec='#2b5797', lw=1.1))
        ax.text(x, 1.4, t, ha='center', va='center', fontsize=9)
    for x0, x1 in [(1.35, 1.55), (3.25, 3.45), (5.15, 5.35), (7.05, 7.25)]:
        ax.annotate('', xy=(x1, 1.4), xytext=(x0, 1.4),
                    arrowprops=dict(arrowstyle='-|>', color='k', lw=1.2))
    ax.text(4.3, 0.35, '共用：覆盖宽度系数 $k$、逐点重叠率 $\\eta=1-d/W$、'
                      '相连最大间距贪心、独立校验程序', ha='center', fontsize=9.5,
            bbox=dict(boxstyle='round', fc='#fffbe6', ec='#d4a017', lw=0.8))
    ax.set_xlim(-0.6, 9.9); ax.set_ylim(0, 2.3)
    savefig(fig, 'fig_flow')


if __name__ == '__main__':
    fig_schematic()
    fig_q1()
    fig_q2()
    fig_q3()
    fig_q4_design()
    fig_q4_multiplicity()
    fig_q4_frontier()
    fig_flow()
    print('all figures done')
