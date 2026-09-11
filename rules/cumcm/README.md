# rules/cumcm —— 规则撰写红线

本目录的规则会**原文进入模型上下文**（instruct bullet + check message），因此一条错规则会直接
污染生成结果；同时 `pass_pattern` 决定 L1 gate 是否放行。以下红线来自 2026-09-11 的目录误报事故。

1. **真源优先**：P0/P1 规则的 `source` 必须指向**已验证论文、官方规范或真题实战记录**。
   不得只凭通用“LaTeX 清单 / 写作计划 / 样式指南”等二手材料立项；沿用二手材料时必须先与
   `extracted_cumcm/*/2_模板_已验证排版_paper.tex`（已验证版式）和官方电子版要求对拍后才能收编。
2. **国赛版式硬约束**：电子版论文 = 摘要页 + 正文 + 附录，**没有目录**。任何规则不得要求
   `\tableofcontents` / `\listoffigures` / `\listoftables` / `\addcontentsline{toc}`；
   出现即违规（见 `cumcm.typeset.0036` v2 与 `cumcm.typeset.0063`）。
3. **pass_pattern 不得把违规特征当合规证据**：例如曾把 `tableofcontents` 列为“结构齐全”的通过证据，
   导致 gate 主动放行目录。通过证据必须是“正确做法”的正面表述。
4. **否定语境防误伤**：fail_pattern 不能匹配被否定的表述，例如“不含承诺书/编号页”“无目录”这类合规声明。
5. **回归测试**：每条 pattern 的修复都要在 `tests/test_gate.py` 配 good/bad 双例，good 必须 pass、bad 必须 violation。
