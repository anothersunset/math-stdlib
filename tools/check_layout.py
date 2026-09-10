# -*- coding: utf-8 -*-
"""排版布局双检查（cumcm.typeset.0023 v2 的配套执行器）。

1. 四句式邻接：每个 [H] 图表环境向前跳过连续浮动体找引出段（须含其 \\ref），
   向后跳过连续浮动体找总结段（须以"从图/由图/该表"等开头，或前 60 字内
   出现"从图…可见/看到/读出"）。
2. 逐页墨迹空白：渲染后测每页正文末行墨迹位置，页底空白 >15% 报警（末页豁免）；
   孤标题检测：页末文本块匹配节标题正则即报警。

依赖：pip install pymupdf（无 numpy 依赖）。
用法：python tools/check_layout.py <paper.tex> <paper.pdf>
退出码：0 = 全部通过；1 = 存在违反。
"""
import re
import sys
from pathlib import Path

import pymupdf

TEX, PDF = sys.argv[1], sys.argv[2]
src = Path(TEX).read_text(encoding='utf-8')
lines = [l for l in src.split('\n') if not l.lstrip().startswith('%')]
src_nc = '\n'.join(lines)

FLOAT_ENV = re.compile(r'\\begin\{(figure|table)\}.*?\\end\{\1\}', re.S)
FIG_PAT = re.compile(
    r'\\begin\{figure\}\[H\].*?\\label\{(fig:[^}]+)\}.*?\\end\{figure\}', re.S)
FLOAT_START = re.compile(r'\\begin\{(figure|table)\}')


def para_blocks(text):
    """按空行分段；跨段的浮动体环境整体视为一个块（is_float=True）。"""
    raw = text.split('\n\n')
    blocks, i = [], 0
    while i < len(raw):
        seg = raw[i]
        m = FLOAT_START.search(seg)
        if m and f'\\end{{{m.group(1)}}}' not in seg:
            j = i
            while j < len(raw) and f'\\end{{{m.group(1)}}}' not in raw[j]:
                j += 1
            blocks.append(('\n\n'.join(raw[i:j + 1]), True))
            i = j + 1
        else:
            is_float = m is not None and f'\\end{{{m.group(1)}}}' in seg
            blocks.append((seg, is_float))
            i += 1
    return blocks


blocks = para_blocks(src_nc)
offsets, pos = [], 0
for b, is_float in blocks:
    offsets.append((pos, pos + len(b), b, is_float))
    pos += len(b) + 2


def block_index_of(idx):
    for k, (s, e, _, _) in enumerate(offsets):
        if s <= idx < e:
            return k
    return len(offsets) - 1


def walk_back(k):
    while k >= 0 and offsets[k][3]:
        k -= 1
    return k


def walk_fwd(k):
    while k < len(offsets) and offsets[k][3]:
        k += 1
    return k


issues = []
for m in FIG_PAT.finditer(src_nc):
    label = m.group(1)
    k = block_index_of(m.start())
    kb, kf = walk_back(k - 1), walk_fwd(k + 1)
    intro = offsets[kb][2] if kb >= 0 else ''
    summ = re.sub(r'\s+', ' ', offsets[kf][2]) if kf < len(offsets) else ''
    introduced = ('\\ref{' + label + '}') in intro
    summarized = bool(re.match(r'^(从图|由图|对照图|结合图|该表|从表)', summ)) or \
        bool(re.search(r'从图~?\\ref\{' + label + r'\}[^。]{0,30}(可见|看到|读出)',
                       summ[:200]))
    ok = introduced and summarized
    if not ok:
        issues.append(f'{label} (引出={introduced}, 总结={summarized})')
        print(f'[VIOLATION] {label}: 引出={introduced} 总结={summarized}')
        if not introduced:
            print('   引出段尾:', re.sub(r'\s+', ' ', intro)[-70:])
        if not summarized:
            print('   总结段头:', summ[:70])
    else:
        print(f'[OK] {label}')

doc = pymupdf.open(PDF)
print('pages:', doc.page_count)
blanks = orphan = 0
for i, page in enumerate(doc):
    ph = page.rect.height
    pix = page.get_pixmap(dpi=40)
    w, h, n = pix.width, pix.height, pix.n
    buf = pix.samples
    # 每行墨迹像素计数（纯 Python，灰度近似 RGB 均值 < 235）
    row_ink = []
    for y in range(h):
        row = buf[y * w * n:(y + 1) * w * n]
        cnt = 0
        for x in range(w):
            px = row[x * n:x * n + 3]
            if (px[0] + px[1] + px[2]) / 3 < 235:
                cnt += 1
        row_ink.append(cnt)
    fs = int(h * (1 - 40 / 841.9))
    inked = [y for y in range(fs) if row_ink[y] > 3]
    last_y = (inked[-1] if inked else 0) / h * ph
    pct = (ph - 70.9 - last_y) / (ph - 141.8) * 100
    if pct > 15 and i + 1 < doc.page_count:
        blanks += 1
        print(f'  p{i+1}: {pct:.0f}% blank')
    blocks_txt = [b for b in page.get_text('blocks')
                  if b[3] < ph - 50 and b[4].strip()]
    if blocks_txt:
        tail = blocks_txt[-1][4].strip().replace('\n', ' ')
        if (re.match(r'^(一、|二、|三、|四、|五、|六、|七、|附录[A-Z]|'
                     r'\d\.\d|\d\.\d\.\d)', tail) and len(tail) < 40):
            orphan += 1
            print(f'  p{i+1}: ORPHAN-HEADING <{tail[:24]}>')
print('blank pages:', blanks, '| orphan headings:', orphan)
ok_all = not issues and blanks == 0 and orphan == 0
print('RESULT:', 'ALL PASS' if ok_all else f'FAIL: {issues}')
sys.exit(0 if ok_all else 1)
