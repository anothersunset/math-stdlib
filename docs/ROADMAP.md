# stdlib 未完成任务总路线图（ROADMAP）

> 本文件列出**所有未完成任务**，并保证每条**可审计、可追溯**：
> 任何一条都能从「变更日志 → git commit(s) → CI run(证据) → 规则/代码」一路追回。

---

## 0. 可审计 / 可追溯约定

**每条任务 = 一个独立 ID + 一个 PR**（或一组 commit），完成后在 `logs/changes/<日期>.md` 追加一条**固定模板**：

```
## <时间> — <任务ID>：<标题>          (批：B3..B10 / 基础设施：I1..I4)
- 类型: 语料新增│改代码│改CI│文档│修复
- 文件: <逐个列出>
- 验证: <命令> → <结果> ；（CI）run <id> → <conclusion>
- 追溯: PR #<n> / merge <sha> / branch <branch-name>
- 状态: done
```

**审核路径**（一条链闭环）：
1. `logs/changes/<日期>.md` —— 看「这轮改了什么 + 验证 + 追溯」。
2. `git show <merge-sha>` —— 看实际 diff。
3. `gh run view <ci-run-id>` —— 看 CI 证据（conclusion / 各步骤）。
4. `python -m engine.index && python tools/check_stdlib.py` —— 复核索引新鲜、审计通过。

**每批的标准验证命令**（提交前必跑，作为 trace 的 evidence）：
```bash
python -m engine.index                        # → indexed N rules
python tools/check_stdlib.py                  # → OK, index fresh
python -m engine.pipe <stage> --domain cumcm  # → 渲染成功（新增规则进入）
python tools/quality_gate.py --file <样例> --stage <stage> --json   # → 新增规则 pass
python -m unittest discover -s tests          # → 12 tests OK
```

---

## 1. 语料填充批次（未完成：B3–B10；已完成 B0/B1/B2）

> 约定：ID 全局递增（当前到 0052）。每批一个 PR，分支 `feat/corpus-b<n>-<slug>`。

| ID | 阶段 | 覆盖模块 | 规则 ID 段 | 条数 | 优先级 | 验证 stage |
|----|------|----------|-----------|------|--------|-----------|
| B3 | model·预测 | 多元回归、ARIMA、指数平滑、灰色GM(1,1)、机器学习、马尔可夫 | 0053–0058 | 6 | P0–P2 | model |
| B4 | model·优化 | LP、ILP/MILP、非线性、动态规划、多目标、图论/网络、指派/运输、目标规划 | 0059–0066 | 8 | P0–P2 | model |
| B5 | model·微分与随机 | ODE(SIR/捕食者-猎物)、差分方程、偏微分、蒙特卡洛、随机规划、排队 | 0067–0072 | 6 | P0–P2 | model |
| B6 | solve·求解 | 收敛/终止、随机种子、GA/SA/PSO/ACO、插值拟合、数值积分、ODE数值、调参、降维、模型简化 | 0073–0084 | 12 | P0–P2 | solve |
| B7 | verify·校验 | 拟合检验、假设检验、交叉验证、残差白噪声/AIC·BIC、灵敏性、稳健性、边界输入、误差指标 | 0085–0092 | 8 | P0–P2 | verify |
| B8 | optimality | KKT/对偶/凸性、多解与可行域、阈值分析、解的物理含义 | 0093–0097 | 5 | P1–P2 | optimality |
| B9 | write/typeset/submit | 问题重述、假设符号、叙述逻辑、结果分析、评价推广、结论引用、语言规范；LaTeX 公式/三线表/插图/伪代码/参考文献；命名/版权/完整性 | 0098–0112 | 15 | P0–P2 | write/typeset/submit |
| B10 | meta | 复盘模板、高频翻车点汇总 | 0113–0115 | 3 | P0–P1 | meta |

小计：新增 63 条 → 语料库预计 **115 条**。

**每批细节（示例 B3，其余同理执行）**：
- 模块：多元回归(0053)/ARIMA(0054)/指数平滑(0055)/灰色GM(1,1)(0056)/机器学习预测(0057)/马尔可夫(0058)。
- 每条含 `instruct`（≥1）+ `check`（pass/fail_pattern 判据）；`source` 引用来源。
- 验证：B3 用 `--stage model`；B6 用 `--stage solve`；…。
- 追溯：branch `feat/corpus-b3-model-pred`；完成后在 changelog 记录 PR#/sha/CI run。

---

## 2. 基础设施 / 质量链路（未完成）

| ID | 任务 | 现状 | 方案 | 验证 |
|----|------|------|------|------|
| I1 | SonarCloud 扫描真正通过（Java 21） | `sonarcloud-github-action` 捆绑 Java 17，SQ Cloud 要求 21 → 失败（非阻塞） | 扫描前用 `actions/setup-java@v4`（temurin 21）并显式指定，或升级到支持 Java 21 的 action/setup | CI 中该步骤 `success`，SonarCloud 报表有结果 |
| I2 | SonarCloud 覆盖率接入（可选） | `sonar.python.coverage.reportPaths=coverage.xml` 已配，但 CI 未产出该文件 | 加 `pip install coverage && coverage run -m unittest discover -s tests && coverage xml` | `coverage.xml` 生成，SonaCloud 显示 coverage 与测试数 |
| I3 | MCP 端到端自检加强 | CI 已有 `mcp_server.py --check` | 用真实 MCP 客户端调用 `query_rules/get_stage_guidance/run_quality_gate/learn_lesson` 并断言返回 | 脚本退出 0 |
| I4 | 规则正则合法性校验 | 个别 pass/fail 正则可能有恒匹配/恒失败风险 | `check_stdlib` 增加对 `re.compile(pass/fail_pattern)` 的校验，报非法/空匹配 | `check_stdlib` 输出新增校验项通过 |

---

## 3. 待确认项（决策点，不阻塞主线）

- 优先级是否按「获奖导向」细化（P0 即覆盖获奖必需？）。
- 是否用 `extracted_cumcm/` 历史方法/论文作为 `source` 引用增强针对性。
- 模型族合并（如“回归族”一条）vs 拆细——影响总条数与维护成本。

---

## 4. 执行节奏 & 状态跟踪

- **节奏**：每批一个 PR（本地验证→CI→merge→changelog 记录）。逐批推进，批与批之间可评审。
- **状态跟踪**：本文件 + `logs/changes/` + `AGENTS.md`§8 三方一致；CI 的「Audit stdlib（index fresh）」保证改规则必先重建索引，避免漂移。
- **完成标记**：每批完成后把其在「状态跟踪」表中标 `✅ done`，并回填 `merge_sha` / `ci_run`。

> 批间如何推进：默认按编号顺序执行（B3→B4→…→B10），基础设施项（I1–I4）穿插执行（I1 建议最先，因它在 CI 中当前为失败态且非阻塞）。
