# stdlib 调整方案 v2 —— 论文本位（按初衷重新校准）

> **北极星**：让一个 agent 拿到本项目，能在 CUMCM 里产出**更高质量、更省人**的论文；
> 并把优秀方法、经验、约束沉淀回库，供后续复用。**判断标准不是规则数/工具精良度，而是“论文产物质量 + 省人”。**

---

## 0. 价值链条

```
题目 + 数据
   │ agent 接管繁琐任务（清洗/选型/求解/校验/写作/排版）
   ▼
已校验的高质量论文（+ 把这次的方法/经验/约束沉淀回库）
```

`engine` 的 9 阶段（read_prob→model→solve→verify→optimality→write→typeset→submit）**恰好就是论文生产步骤**，方向正确；本方案只重排“往哪砸钱”。

## 1. 繁琐任务 → 高价值点（决定优先级）

| 繁琐任务 | 现有规则 | 对论文质量的边际价值 | 优先级 |
|---|---|---|---|
| 数据清洗/预处理 | B1（7 条） | 中（省时） | 中 |
| 模型选择 + **理由** | 0030 + B2 | **高**（学生最弱是“为什么用这模型”） | 高 |
| 求解与数值实现 | 0032 | 中（省时） | 中 |
| **验证（含数学校验）** | 0033 及 verify 族 | **最高**（收敛/约束/残差/单位，错了毁论文） | **最高** |
| **论文结构+行文** | 0035 等 | **极高**（评委打分大头） | **最高** |
| 排版（LaTeX/符号/图表/文献） | 0036 等 | 高（规范=像优秀论文） | 高 |
| 交付 | 0037 | 低 | 低 |

> 核心洞察：论文质量由**验证充分性 + 写作规范 + 模型理由 + 敏感性分析**决定，而非“模型多花哨”。
> 因此**不把 60% 精力放在堆建模规则上**。

## 2. 成功指标（论文本位，替代工程 precision/recall）

| 指标 | 测法 | 目标 |
|---|---|---|
| **论文质量分（A/B）** | 固定 1 道历史题，agent 有/无本 stdlib 各跑一次，评委式 rubric 打分（摘要规范/模型合理/解法严谨/验证充分/表达排版） | ✅ 实测达成：with 62.5 / without 36.25 / **delta +26.25**（glm-5.3-flash，2023B，盲评 rubric 加权归一 0–100；证据 `benchmarks/ab_result_glm-5.3-flash.json`） |
| **人工小时节省** | “题目→可交稿”所需人工小时 | 显著下降 |
| **L3 拦截数** | 真实解题中可执行校验拦下的**真实错误**数（约束违反/残差不合格/单位错/不收敛） | ✅ 实测达成：拦截 4、误报 0（`demo/e2e_2023B/l3_interception.json`） |
| **阶段覆盖** | agent 是否 9 阶段均有规则支撑并产出证据 | ✅ 实测达成：9/9（`demo/e2e_2023B/summary.json`） |
| **真源覆盖** | P0 规则是否有 `source` 指向真实题目/优秀论文 | 100% |

## 3. 优先级重排 P0–P5（替代原 Phase 0-6 顺序）

> 任务 ID（G/Q/S/M/L/B）沿用，以便追溯；此处仅按“是否直接提升论文质量/省人”划入 P0–P5。

### P0 —— 治理 + 论文级基准（先能测“有没有变好”）
- **G1** 全仓 UTF-8 + `.editorconfig`（修 `ci.yml`、`quality_gate.py` docstring 乱码）。
- **G2** **论文级基准**：1 道历史题 + 评委式 rubric 打分脚本，产出 `baseline.json`（替代大而全 benchmark）。
- **G3** evidence / audit schema（机器可读证据）。

### P1 —— 真源知识库 + L3 可执行校验（价值核心 + 差异化）
- **K1** 从 `extracted_cumcm/` 提炼规则 `source`：让规则指向真实题目/优秀论文（而非通用教科书）。
- **Q1/Q2** 可执行校验（能拦毁论文的隐性错误）：权重/概率和为 1、约束可行性、残差白噪声/平稳(ADF/Ljung-Box)、单位/量纲一致、收敛与随机种子复现、敏感性分析完整性。
- **Q3/Q5** ✅ 每个校验器 ≥3 正 + ≥3 反；`applicability` 适用条件判定（见 `tests/test_checks.py`、`checks/registry.py`）。

### P2 —— 9 阶段 agent 闭环（产品闭环）
- **M2** 端到端：agent 在每阶段“取规则→套用→被校验→留证据”。
- 每阶段输出带 `rule_id → status/evidence` 的审计片段。

### P3 —— B9 写作/排版规则族（对打分杠杆最大）
- 摘要规范、问题重述、假设与符号表、结果表述、评价推广、结论引用、语言规范、LaTeX 公式/三线表/插图/伪代码/参考文献。
- 每条带 source（真实优秀论文里怎么写的）+ 正/反例。

### P4 —— B3/B4/B6 建模族（方法 + 理由 + 敏感性）
- B3 预测 / B4 优化 / B6 求解（收敛、种子、调参、降维）。
- 重点补“为什么用这模型”与“敏感性分析”两类规则。

### P5 —— 最小 TypeScript 控制面（工程质量手段，不喧宾夺主）
- **S1/S2/S3/S4**：规则 schema v2 + spec 编译器（strict）+ typed 错误模型。
- **M1/M3**（精简）：typed MCP 契约 + 最小打包。
- **不做**：全面双轨差分（S5 降为“TS 实现 + Python 对拍脚本”）、Rust、全面学习闭环自动化。

> 语言选择只是工程质量手段：**TS 管“控制面”（规范编译/校验调度/MCP），Python 保留数学执行面**。别为类型系统“重写一切”。

## 4. 规则 schema v2（支撑“可信任 + 可追溯”）

```yaml
name: cumcm.verify.residual-whiteness
version: 2
status: active
domain: cumcm
stage: verify
priority: P0
confidence: high
source: { type: real_award, reference: "extracted_cumcm/XXXX.md" }
applies_when: [ model.family in ["ARIMA","SARIMA","state_space"] ]
does_not_apply_when: [ model.family in ["deterministic","neural_network"] ]
checks:
  - kind: heuristic
    patterns: { suggest_check: "(残差|白噪声|Ljung-Box)" }
    confidence: low
  - kind: executable
    entrypoint: python:checks.timeseries:check_residual_whiteness
    parameters: { lag: 12, alpha: 0.05 }
    required_evidence: [test_name, statistic, p_value, sample_size]
```

## 5. 审计 / 追溯（机器化）

新增 `logs/runs/<task-id>/<timestamp>.json` evidence manifest：

```json
{
  "schema_version": 1, "task_id": "K1", "spec": "specs/features/K1-grounding.md",
  "branch": "feat/k1-grounding", "commit": "abc123", "pr": 12,
  "ci_run": 34331123938,
  "commands": [{ "command": "python -m engine.index", "exit_code": 0 }],
  "artifacts": [{ "path": "reports/grounding.json", "sha256": "..." }],
  "result": "pass"
}
```

CI 强制：任务在 ROADMAP；PR 含对应 spec；新规则有正/反例；索引新鲜；evidence 合 schema；merge 后回填 commit/CI。

## 6. 技术栈

| 层 | 技术 | 职责 |
|---|---|---|
| Specs | Markdown + JSON Schema | 规则/证据/审计契约 |
| 控制面 | TypeScript 5.x strict | spec 编译器、检查器调度、MCP server |
| 数学执行面 | Python 3.12 + NumPy/SciPy/pandas/statsmodels | 统计/优化/拟合/可视化等可执行检查 |
| 测试 | Vitest + Python pytest/unittest | 单测 / 对拍 / 论文级基准 A/B |
| 静态分析 | ESLint + Pyright + SonarCloud | 反馈闭环 |
| 打包 | npm 包 + Python worker（仅在真有第三方消费时） | 版本化复用 |

## 7. 风险与回退

- **最大坑**：引擎/语言/流程都完善了，但 `extracted_cumcm/` 的真东西没进规则库 → 空壳。**真源必须是上一届强队的做法**。
- **回退**：TS 未达标即维持 Python 默认；校验器未达 precision 阈值即降级为启发式并降 confidence。
- 状态跟踪 = 本文件 + `logs/changes/` + `logs/runs/` + `task_tracker` 四方一致。
