# 端到端演示：2023B 多波束测线问题（真实 MCP stdio 通道）

- 运行时间：2026-09-09T21:12:46
- 通道：子进程启动 tools/mcp_server.py，NDJSON JSON-RPC（2025-06-18）
- 阶段覆盖：9/9，每阶段均取规则并产出 rule_id→status/evidence 审计片段
- L1 汇总：total=29 pass=29 missing=0 violation=0
- L3 拦截：caught=4 false_positives=0 non_applicable_safe_error=True

## 各阶段审计

| 阶段 | 规则数 | total | pass | missing | violation | L3 |
|---|---|---|---|---|---|---|
| read_prob | 11 | 6 | 6 | 0 | 0 | - |
| model | 13 | 4 | 4 | 0 | 0 | - |
| solve | 6 | 4 | 4 | 0 | 0 | - |
| verify | 4 | 1 | 1 | 0 | 0 | verify:exec:scores_range |
| optimality | 7 | 4 | 4 | 0 | 0 | - |
| write | 9 | 5 | 5 | 0 | 0 | - |
| typeset | 5 | 3 | 3 | 0 | 0 | - |
| submit | 4 | 1 | 1 | 0 | 0 | - |
| meta | 3 | 1 | 1 | 0 | 0 | - |

## L3 拦截矩阵（错误注入 → 正确孪生）

| checker | 注入错误 | 错误输入 | 修正输入 |
|---|---|---|---|
| weights_sum | AHP 判断矩阵行平均未归一化（和为 1.15） | fail | pass |
| scores_range | 一条测线重叠率 0.095 低于 10% 设计下界 | fail | pass |
| residual_whiteness | 拟合残差呈趋势（强自相关），模型漏检系统项 | fail | pass |
| probabilities_sum | 马尔可夫转移概率行和为 1.1 | fail | pass |

原始证据见 audit/*.json 与 l3_interception.json。
