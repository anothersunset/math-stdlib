# -*- coding: utf-8 -*-
"""生成论文用的 LaTeX 数字宏与表格体（在 code 目录下运行）

用法（产物打印到标准输出，由重定向保存，脚本不做文本文件写入）：
  python gen_numbers.py numbers            > out/paper/numbers.tex
  python gen_numbers.py tab_q1             > out/paper/tab_q1_body.tex
  python gen_numbers.py tab_q2             > out/paper/tab_q2_body.tex
  python gen_numbers.py tab_q3             > out/paper/tab_q3_body.tex
  python gen_numbers.py tab_q4_bands       > out/paper/tab_q4_bands_body.tex
  python gen_numbers.py tab_q4_lines       > out/paper/tab_q4_lines_body.tex
  python gen_numbers.py report             # 摘要数字打印到 stderr 供核对
"""
import sys
import json
import numpy as np

import geom

THETA, ALPHA = 120.0, 1.5
PHI = THETA / 2
NM = geom.NM

# ------------------------------------------------问题1/2
dist1 = np.array([-800, -600, -400, -200, 0, 200, 400, 600, 800], float)
D1 = 70.0 - dist1 * np.tan(np.radians(ALPHA))
W1 = geom.coverage_width(D1, np.radians(ALPHA), PHI)
eta1 = 1.0 - 200.0 / W1
eta1[0] = np.nan

dist2 = np.array([0, 0.3, 0.6, 0.9, 1.2, 1.5, 1.8, 2.1])
betas = [0, 45, 90, 135, 180, 225, 270, 315]
W2_tab = {}
for b in betas:
    br = np.radians(b)
    Dd = 120.0 + dist2 * NM * np.tan(np.radians(ALPHA)) * np.cos(br)
    gam = np.arctan(np.tan(np.radians(ALPHA)) * abs(np.sin(br)))
    W2_tab[b] = geom.coverage_width(Dd, gam, PHI)

# ------------------------------------------------问题3
q3 = np.load('out/q3_lines.npz')
lines, Dl, Wl = q3['lines'], q3['depth'], q3['width']
n3 = len(lines)
tot3 = n3 * float(q3['len_y'])
xs3 = np.linspace(-float(q3['half_x']), float(q3['half_x']), 2000001)
D_of_x = 110.0 - xs3 * np.tan(np.radians(ALPHA))
W_of_x = geom.coverage_width(D_of_x, np.radians(ALPHA), PHI)
n_star3 = float(np.trapezoid(1.0 / (0.9 * W_of_x), xs3))

# ------------------------------------------------问题4
q4f = json.load(open('out/q4_final.json', encoding='utf-8'))
q4d = json.load(open('out/q4_directions.json', encoding='utf-8'))
q4k = json.load(open('out/q4_summary.json', encoding='utf-8'))
q4_2d = json.load(open('out/q4_2d.json', encoding='utf-8'))
ver2 = json.load(open('out/verify_2d.json', encoding='utf-8'))
q4bl = json.load(open('out/q4_baseline.json', encoding='utf-8'))
ver = json.load(open('out/verify.json', encoding='utf-8'))
z4 = np.load('out/q4_final_lines.npz')
edges = z4['edges']

_xs = np.load('out/xs.npy') * NM
_ys = np.load('out/ys.npy') * NM
_Z = np.load('out/Z.npy')
L_star4 = float(np.mean(1.0 / _Z) / (0.9 * geom.width_coefficient(ALPHA, THETA))
                * _xs[-1] * _ys[-1])

import q4_design as Q
excess_shallow = 0.0
excess_deep = 0.0
for bi in range(6):
    lines_b = z4[f'band_{bi}']
    ya, yb = edges[bi], edges[bi + 1]
    ys = np.arange(ya, yb + Q.Y_STEP / 2, Q.Y_STEP)
    e_p = np.stack([Q.swath_edges(x, ys, +1)[0] for x in lines_b])
    e_m = np.stack([Q.swath_edges(x, ys, -1)[0] for x in lines_b])
    left = lines_b[:, None] - e_m
    right = lines_b[:, None] + e_p
    D_lines = np.stack([Q.bilinear(np.full(len(ys), x), ys) for x in lines_b])
    Wsh = geom.coverage_width(np.minimum(D_lines[:-1], D_lines[1:]), 0.0, PHI)
    Wdp = geom.coverage_width(np.maximum(D_lines[:-1], D_lines[1:]), 0.0, PHI)
    for i in range(len(lines_b) - 1):
        s = lines_b[i + 1] - lines_b[i]
        ol = np.clip(np.minimum(right[i], right[i + 1])
                     - np.maximum(left[i], left[i + 1]), 0, None)
        excess_shallow += float(np.sum(((1.0 - s / Wsh[i]) > 0.20) & (ol > 0))
                                * Q.Y_STEP)
        excess_deep += float(np.sum(((1.0 - s / Wdp[i]) > 0.20) & (ol > 0))
                             * Q.Y_STEP)

slope_deg = np.degrees(np.arctan(np.hypot(*np.gradient(
    _Z, _ys[1] - _ys[0], _xs[1] - _xs[0]))))


def art_numbers():
    kcoef = geom.width_coefficient(ALPHA, THETA)
    m = {
        'kCoef': f'{kcoef:.4f}',
        'Wcenter': f'{W1[4]:.2f}',
        'etaOneA': f'{eta1[1]*100:.2f}', 'etaOneB': f'{eta1[-1]*100:.2f}',
        'WtwoZero': f'{W2_tab[0][0]:.1f}',
        'WtwoNinety': f'{W2_tab[90][0]:.1f}',
        'WtwoBetaZeroEnd': f'{W2_tab[0][-1]:.1f}',
        'WtwoBetaEnd': f'{W2_tab[180][-1]:.1f}',
        'nThree': f'{n3}', 'lenThree': f'{tot3:.0f}',
        'lenThreeNm': f'{tot3/NM:.2f}', 'nstarThree': f'{n_star3:.2f}',
        'xOneThree': f'{lines[0]:.1f}', 'dOneThree': f'{Dl[0]:.2f}',
        'wOneThree': f'{Wl[0]:.1f}', 'xLastThree': f'{lines[-1]:.1f}',
        'dLastThree': f'{Dl[-1]:.2f}', 'wLastThree': f'{Wl[-1]:.1f}',
        'nFourK': f"{q4k['n']}", 'lenFourK': f"{q4k['total_len']/1000:.1f}",
        'exFourK': f"{q4k['excess_len']/1000:.1f}",
        'nFour': f"{q4f['n_seg']}", 'lenFour': f"{q4f['total_len']/1000:.1f}",
        'lenFourNm': f"{q4f['total_len']/NM:.1f}",
        'exFour': f"{q4f['excess_len']/1000:.1f}",
        'etaFourMax': f"{q4f['eta_max']*100:.1f}",
        'nFourEW': f"{q4d['东西向']['n']}",
        'lenFourEW': f"{q4d['东西向']['total_len_m']/1000:.1f}",
        'lenStarFour': f'{L_star4/1000:.0f}',
        'lenStarFourZero': f'{L_star4*0.9/1000:.0f}',
        'exShallow': f'{excess_shallow/1000:.1f}',
        'exDeep': f'{excess_deep/1000:.1f}',
        'nTwoD': f"{q4_2d['n_leaves']}",
        'segTwoD': f"{q4_2d['leaf_list'] and sum(l['n'] for l in q4_2d['leaf_list'])}",
        'lenTwoD': f"{q4_2d['total_len']/1000:.1f}",
        'lenTwoDNm': f"{q4_2d['total_len']/NM:.1f}",
        'exTwoD': f"{q4_2d['excess']/1000:.1f}",
        'etaTwoDMax': f"{q4_2d['eta_max']*100:.1f}",
        'verExTwoD': f"{ver2['excess_len']/1000:.1f}",
        'naiveLen': f"{q4bl['total_len']/1000:.1f}",
        'naiveMiss': f"{q4bl['missed_pct']:.2f}",
        'naiveEx': f"{q4bl['excess_len']/1000:.1f}",
        'naiveN': f"{q4bl['n']}",
        'verExFour': f"{ver['q4']['excess_len']/1000:.1f}",
        'verMissFour': f"{ver['q4']['missed_pct']:.4f}",
        'zmin': f'{_Z.min():.1f}', 'zmax': f'{_Z.max():.1f}',
        'zmean': f'{_Z.mean():.1f}',
        'slopemed': f'{np.percentile(slope_deg, 50):.2f}',
        'slopemax': f'{slope_deg.max():.2f}',
    }
    out = '% 自动生成：gen_numbers.py（与 out/ 结果文件同源）\n'
    for k, v in m.items():
        out += f'\\newcommand{{\\{k}}}{{{v}}}\n'
    return out


def art_tab_q1():
    rows = []
    rows.append('测线距中心点处的距离/m & '
                + ' & '.join(f'{int(x)}' for x in dist1) + r' \\')
    rows.append('海水深度/m & '
                + ' & '.join(f'{d:.2f}' if x != 0 else '70'
                             for x, d in zip(dist1, D1)) + r' \\')
    rows.append('覆盖宽度/m & ' + ' & '.join(f'{w:.2f}' for w in W1) + r' \\')
    cells = ['——' if np.isnan(e) else f'{e*100:.2f}' for e in eta1]
    rows.append('与前一条测线的重叠率/\\% & ' + ' & '.join(cells) + r' \\')
    rows.append(r'\bottomrule')   # \bottomrule 置于表体文件内，规避 \input 末尾残留 token
    return '\n'.join(rows)


def art_tab_q2():
    rows = []
    for b in betas:
        rows.append(f' & {b} & '
                    + ' & '.join(f'{w:.1f}' for w in W2_tab[b]) + r' \\')
    rows.append(r'\bottomrule')
    return '\n'.join(rows)


def art_tab_q3():
    rows = []
    for i in range(n3):
        s = f'{lines[i-1]-lines[i]:.1f}' if i > 0 else '——'
        rows.append(f'{i+1} & {lines[i]:.1f} & {s} & {Dl[i]:.2f} & {Wl[i]:.1f}'
                    + r' \\')
    rows.append(r'\bottomrule')
    return '\n'.join(rows)


def art_tab_q4_bands():
    rows = []
    for bi, meta in enumerate(q4f['bands']):
        rows.append(f"{bi+1} & [{meta['ya']:.0f}, {meta['yb']:.0f}] & "
                    f"{meta['n']} & {meta['n']*meta['span']/1000:.1f} & "
                    f"{meta['excess']/1000:.1f} & {meta['eta_max']*100:.1f}"
                    + r' \\')
    rows.append(r'\bottomrule')
    return '\n'.join(rows)


def art_tab_q4_lines():
    # 供 longtable 使用：仅数据行（表头与 \bottomrule 在 paper.tex 中定义）
    rows = []
    for bi in range(6):
        lines_b = z4[f'band_{bi}']
        ya, yb = edges[bi], edges[bi + 1]
        vals = [f'{v:.1f}' for v in lines_b]
        ncol, nrow = 4, int(np.ceil(len(vals) / 4))
        vals += [''] * (nrow * ncol - len(vals))
        for r in range(nrow):
            chunk = vals[r * ncol:(r + 1) * ncol]
            rows.append(f'{bi+1} & [{ya:.0f},{yb:.0f}] & '
                        + ' & '.join(chunk) + r' \\')
    return '\n'.join(rows)


def art_tab_q4_2d():
    """二维自适应分区坐标表（longtable 体：叶头行 + 每 4 个坐标一行）
    叶头不使用 \\multicolumn（longtable 体内首行 \\multicolumn 存在兼容问题）。"""
    z2 = np.load('out/q4_2d_leaves.npz')
    orient, bounds = z2['orient'], z2['bounds']
    rows = []
    for i in range(len(orient)):
        o = str(orient[i])
        x0, x1, y0, y1 = bounds[i]
        lines = z2[f'leaf_{i}']
        rng = (f'y$\\in$[{y0:.0f},{y1:.0f}]' if o == 'NS'
               else f'x$\\in$[{x0:.0f},{x1:.0f}]')
        ori = '南北向' if o == 'NS' else '东西向'
        rows.append(f'\\textbf{{叶 {i+1}（{ori}，{rng}）}} & & & & \\\\')
        vals = [f'{v:.1f}' for v in lines]
        nrow = int(np.ceil(len(vals) / 4))
        vals += [''] * (nrow * 4 - len(vals))
        for r in range(nrow):
            rows.append(' & ' + ' & '.join(vals[r * 4:(r + 1) * 4]) + r' \\')
    return '\n'.join(rows)


def art_tab_q4_2d_leaves():
    rows = []
    z2 = np.load('out/q4_2d_leaves.npz')
    orient, bounds = z2['orient'], z2['bounds']
    for i in range(len(orient)):
        o = str(orient[i])
        x0, x1, y0, y1 = bounds[i]
        lines = z2[f'leaf_{i}']
        L = len(lines) * ((x1 - x0) if o == 'EW' else (y1 - y0))
        rng = (f'[{y0:.0f},{y1:.0f}]' if o == 'NS' else f'[{x0:.0f},{x1:.0f}]')
        rows.append(f'{i+1} & {"南北向" if o == "NS" else "东西向"} & {rng} & '
                    f'{len(lines)} & {L/1000:.1f}' + r' \\')
    rows.append(r'\bottomrule')
    return '\n'.join(rows)


def main():
    # Windows 下禁用 \n -> \r\n 翻译：CRLF 会破坏 XeLaTeX 表格内的 \bottomrule
    sys.stdout.reconfigure(newline='')
    arts = {'numbers': art_numbers, 'tab_q1': art_tab_q1, 'tab_q2': art_tab_q2,
            'tab_q3': art_tab_q3, 'tab_q4_bands': art_tab_q4_bands,
            'tab_q4_lines': art_tab_q4_lines, 'tab_q4_2d': art_tab_q4_2d,
            'tab_q4_2d_leaves': art_tab_q4_2d_leaves}
    name = sys.argv[1] if len(sys.argv) > 1 else 'report'
    if name == 'report':
        print(f"P3: n={n3}, total={tot3:.0f} m, n*={n_star3:.3f}", file=sys.stderr)
        print(f"P4 final: n={q4f['n_seg']}, total={q4f['total_len']:.0f} m, "
              f"excess={q4f['excess_len']:.0f} m", file=sys.stderr)
        print(f"P4 ideal-len(eta>=10%)={L_star4/1000:.0f} km, "
              f"ideal-len(eta>=0)={L_star4*0.9/1000:.0f} km, "
              f"excess(shallow)={excess_shallow/1000:.1f}, "
              f"excess(deep)={excess_deep/1000:.1f}", file=sys.stderr)
        return
    sys.stdout.write(arts[name]())


if __name__ == '__main__':
    main()
