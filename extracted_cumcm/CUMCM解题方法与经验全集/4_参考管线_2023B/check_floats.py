# -*- coding: utf-8 -*-
"""检查 paper.tex 中每个浮动体前后的文本行，确认位于引出段与总结段之间"""
import re

lines = open('../paper/paper.tex', encoding='utf-8').read().split('\n')
floats = [(i + 1, l) for i, l in enumerate(lines)
          if re.match(r'\\begin\{(table|figure)\}', l)]
BSL = '\\'
for n, l in floats:
    kind = 'table' if 'table' in l else 'figure'
    j = n - 2
    prev = ''
    while j >= 0:
        s = lines[j].strip()
        if s and not s.startswith(BSL) and not s.startswith('%'):
            prev = s[:36]
            break
        j -= 1
    k = n
    while '}end'.replace('}end', '') and ('end{' + kind + '}') not in lines[k]:
        k += 1
    nxt = ''
    if k + 1 < len(lines):
        s = lines[k + 1].strip()
        nxt = s[:36] if s else '(空行)'
    print(f'L{n:>3} {kind:<7} 前段尾: {prev:<38} 后段头: {nxt}')
