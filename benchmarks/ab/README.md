# A/B 论文质量基准 —— 执行交接（A2，交给 zcode 执行）

> 交接时间：2026-09-09。交接人：OpenHands 会话（已完成 A1/A3）。
> 执行模型：**glm-5.3-flash**（Zhipu，`openai/glm-5.3-flash` @ `open.bigmodel.cn`）。

## 0. 项目现状（已完成，无需重做）

- main = `6d6c4ed`，PR #12–#20 全部 merged，CI 绿。
- **阶段覆盖 ✅ 实测 9/9**（`demo/e2e_2023B/summary.json`，真实 MCP stdio 通道）。
- **L3 拦截 ✅ 实测 4 拦截 / 0 误报**（`demo/e2e_2023B/l3_interception.json`）。
- 62 条规则、L1 适用性过滤（`type: text`）、55 tests 全绿。
- ROADMAP 剩余缺口：**论文质量分（A/B）** 与 人工小时节省。本包只做 A/B。

## 1. 任务定义（A2）

同一道历史真题（2023B，题目原文见 `problem_2023B.md`，提取自已验证语料论文），
用 glm-5.3-flash 跑两次，**唯一差异**是是否附带规则标准库指导包：

| 臂 | Prompt 文件 | 内容 |
|---|---|---|
| 无 stdlib | `prompt_without_stdlib.md` | 题目 + 交付要求 |
| 有 stdlib | `prompt_with_stdlib.md` | 题目 + 交付要求 + **guidance_pack.md**（55 条 P0/P1 规则渲染，21.4KB） |

每次运行产出一篇简化版解题论文（摘要/问题分析/模型/求解数值结果/检验/评价）。

## 2. 执行协议（严格按此执行）

1. **串行**：两次运行绝对不能并行。已实测：并行 + 会话并发会触发智谱账户限流
   （`LLMRateLimitError: 您的账户已达到速率限制`）。两臂之间至少间隔 3–5 分钟；
   遇到限流错误等待 3 分钟后重试同一臂。
2. 每臂一次全新会话/上下文（不要让第二臂看到第一臂的任何输出）。
   - 用你（zcode）自身执行时：第一臂不带指导包作答并保存输出后，**清空上下文或开新会话**再跑第二臂。
   - 若使用 OpenHands 后端：参考本包脚本思路（POST /api/conversations，
     events 信封键为 `items`，`events/search?limit>200` 会 500）。
3. 产出原样保存（不得润色/修改模型输出）：
   - `runs/without_stdlib.md`
   - `runs/with_stdlib.md`
4. 评分：按 `benchmarks/rubric.json`——5 维（abstract 0.15 / model_choice 0.20 /
   solution_rigor 0.25 / verification 0.25 / expression 0.15），每维 0–4 分，
   加权和归一到 0–100。**每个维度必须引用被评文本中的原句作为证据**；
   评分时两份输出以匿名（Paper A / Paper B、顺序打乱）方式呈现，评完再对号。
5. **禁止编造**：某臂失败就记 `null` 并写明原因；分数必须有证据支撑。

## 3. 交付物

- `benchmarks/ab/runs/without_stdlib.md`、`runs/with_stdlib.md`（原始输出）
- `benchmarks/ab_result_glm-5.3-flash.json`：schema 参考 `benchmarks/baseline.json` 的
  `paper_ab`（每个维度分数 + evidence 引句 + total + delta + 协议说明 + 模型 + 时间戳）
- 更新 `benchmarks/baseline.json` 的 `paper_ab`（填入实测分与 delta，替换 null）
- 更新 `docs/ROADMAP.md` 指标表「论文质量分（A/B）」行 → 实测结果 + 指向结果文件
- `logs/changes/2026-09-09.md` 顶部新增条目（类型、改动、测试、追溯 PR 号）
- 走分支 + PR，CI 绿后合并，并回填变更日志的追溯字段

## 4. 提交前自检

- `python -X utf8 -m unittest discover -s tests` → 55 passed（不得引入回归）
- `python -X utf8 tools/check_utf8.py --quiet` → 0 ERR
- `python -X utf8 tools/check_stdlib.py` → OK
- 结果 JSON 可被 `json.load` 解析且各维分数 ∈ [0,4]

## 5. 给 zcode 的即贴启动提示词

```
读取 benchmarks/ab/README.md 并完整执行其中的 A2 协议：
用 glm-5.3-flash 按 prompt_without_stdlib.md 与 prompt_with_stdlib.md 各跑一次
（严格串行、防限流），输出存 benchmarks/ab/runs/，按 benchmarks/rubric.json
匿名评分并写 benchmarks/ab_result_glm-5.3-flash.json，更新 baseline.json 的
paper_ab 与 docs/ROADMAP.md 指标行，写变更日志，走 PR 合并。
禁止并行两次运行；禁止编造分数或输出。
```
