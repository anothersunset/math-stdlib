# stdlib 调整方案（重新设计的执行路线）

> 本方案是对「按数量扩规则」思路的一次**整体重设计**：改为
> **spec 契约 + TypeScript(strict) 控制面 + Python 数学执行面 + 基准评测** 驱动。
> 目标不是"有多少条规则"，而是"规则可被信任地调用、能真正确认数学问题、可审计可追溯"。

---

## 0. 一句话策略

**先建可验证的地基（编码/契约/指标/三级检查），再扩充语料；用 TS 管编译与调度、Python 管数学计算；每项产出机器可读证据，从变更日志→commit→CI 一路可追溯。**

## 1. 现状缺陷 → 处置（先对齐"为什么改"）

| 缺陷 | 处置 |
|---|---|
| 质量闸=正则，只会查"关键词在不在"，且 fail 优先、易误报 | 降级为 L1 启发式；新增 L2 结构性、L3 可执行（数值证据） |
| 引擎有类型注解但无类型检查 | 控制面迁 TypeScript(strict)，`tsc --noEmit` 进 CI；Python 另加 Pyright strict |
| schema/check_stdlib/quality_gate 校验逻辑分散 | 建单一 **spec 编译器**，所有路径共用 |
| 编码脆性（乱码 / 无 editorconfig） | 全仓 UTF-8 校验 + `.editorconfig` + CI 强制 |
| 学习闭环单向（草稿不自动回灌） | draft→(自动生成反例)→review→promote→全量回归，且**只能人工 promote** |
| 单租户、无打包/版本/契约 | 打包为带版本、typed 契约的 stdlib，MCP 契约 JSON Schema 化 |
| 无基准、无指标 | 建 `benchmarks/`，指标化验收（见 §2） |
| 追溯靠文档自觉 | `logs/runs/<task-id>/<ts>.json` evidence + CI 强制一致性 |

## 2. 目标与成功指标（替代"115 条"）

**产品目标**——输入（赛题/数据/方案/代码/论文/结果），输出：
方法族推荐 + 理由/不适用条件 + 建模步骤 + 可执行检查 + 证据 + 置信度 + 来源 + 审计报告。

**核心指标**：

| 指标 | 含义 | 目标 |
|---|---|---|
| Applicable precision | 被激活规则中真正适用的占比 | ≥90% |
| Violation precision | 报出违规中是真问题的占比 | ≥90% |
| False-positive rate | 正确产物被误报占比 | ≤10% |
| Executable-check ratio | 有可执行检查器的 P0 规则占比 | 30%→70% |
| Provenance coverage | 有可靠来源+适用边界的规则占比 | P0 100% |
| End-to-end success | 从题目到可审计结果的 agent 成功率 | 种子题 100% |

**每条新增规则验收**：≥1 正例 + 1 反例；P0 必须有 source 与 applies/does-not-apply；重要规则配可执行检查器。

## 3. 三级检查体系（核心架构）

| 层 | 输入 | 判定 | 结果命名 | 可信度 |
|---|---|---|---|---|
| L1 启发式 | 文本 | 经验规则/关键词+简单数值 | `heuristic_pass/warning/missing/uncertain` | 低（带 confidence） |
| L2 结构性 | 结构化 JSON | 维度/范围/格式/哈希/约束 | `structural_pass/fail` | 高（确定性） |
| L3 可执行 | 数据+代码 | 真实统计检验/数值验证 | `verified_pass/fail` | 最高（数值证据） |

命名**禁止混用**：`heuristic_pass` ≠ `verified_pass`。正则仅作为 L1 的一个子工具（置信度最低）。

**示例（权重合理性）**：
- L1：文本含"权重.*和为1" → `heuristic_pass`（conf 0.5，提示应做结构性校验）。
- L2：`weights=[0.4,0.35,0.25]`，`|sum-1|<=1e-6` → `structural_pass`。
- L3：真实统计检验（残差 Ljung-Box / ADF / 约束代入）→ `verified_pass/fail` 带 p 值。

## 4. 技术栈与分层决策

| 层 | 技术 | 职责 |
|---|---|---|
| Specs | Markdown + JSON Schema | 规则/结果/证据/审计契约 |
| 控制面 | **TypeScript 5.x strict** | spec 编译器、索引、质量闸调度、MCP server、CLI |
| 运行时校验 | JSON Schema + Ajv（或 TypeBox） | 类型化校验 |
| 数学执行面 | **Python 3.12** + NumPy/SciPy/pandas/statsmodels | 统计/优化/拟合/可视化等可执行检查 |
| Python 类型 | Pyright strict | 执行面类型安全 |
| MCP | TypeScript MCP SDK | 供其它 agent 调用 |
| 测试 | Vitest + Python pytest/unittest | 单测/差分/基准 |
| 静态分析 | ESLint + Pyright + SonarCloud | 反馈闭环 |
| 打包 | npm 包 + Python worker 包 | 可安装版本化 stdlib |

> 选 TS 而非 Rust：控制面无需极端性能，MCP/JSON/Node 生态顺，渐进可迁移；Rust 留作未来"离线单文件/高并发"再议。Python 保留在数学计算生态最强处。

## 5. 分阶段任务路线（Phase 0–6）

> 每任务 = 一个 ID + 一个 PR；本地验证→CI→merge→记 `logs/runs` evidence + changelog trace。

### Phase 0 — 基线与治理
- **G1** 全仓 UTF-8 校验 + `.editorconfig`（顺手修 `ci.yml`、`quality_gate.py` docstring 乱码）
- **G2** 建 `benchmarks/`：3–5 个代表题，当前规则最小正/反例，产出 `baseline.json`（记录现状误报/漏报数字）
- **G3** 机器可读 evidence/审计格式定义（`result.evidence/audit.schema`）
- **G4** changelog/trace CI 强制（任务在 ROADMAP、新规则有正反例、索引新鲜、evidence 合 schema）

### Phase 1 — Spec 契约 + TS strict 编译器
- **S1** `specs/contracts/rule.schema.json`（v2 字段：confidence/source/applies_when/checks[]）
- **S2** `tsconfig`(strict) + TypeScript 工程骨架（npm 包）
- **S3** spec 编译器：编译全部 `.mdc`，精确报错（非法正则/错枚举/重复 id/错 stage/缺 source）
- **S4** typed 错误模型（错误码如 `RULE_E004` + 行列定位）
- **S5** Python/TypeScript 差分测试（50 组 golden，双轨输出 canonical diff 一致）

### Phase 2 — 合并到 S5（不单独列，S5 即切换门槛）
- at least 50 golden；一致后默认实现切到 TS，Python 降为参考。

### Phase 3 — 可执行检查器
首批高价值（8–10 个）：
- **Q1** 权重/概率和为 1；TOPSIS 贴近度/DEA 效率范围；约束满足；随机种子复现
- **Q2** 回归残差指标、ADF / Ljung-Box / Shapiro / Levene；交叉验证泄漏
- **Q3** 单位/量纲一致性、目标函数重算、KKT / 对偶间隙、灵敏性
- **Q4** 每个检查器 ≥3 正 + ≥3 反；benchmark 误报/漏报显著优于 Phase 0
- **Q5** `applicability` 条件判定（什么时候该/不该用某规则）

### Phase 4 — MCP 产品化
- **M1** typed MCP 契约（工具入参/返回 JSON Schema）：`compile_rules/query_rules/plan_model/get_stage_guidance/run_quality_gate/run_executable_check/record_lesson/promote_rule/get_trace`
- **M2** MCP 端到端测试（init + 每工具 ≥1 真实用例）
- **M3** 打包 + 版本化（npm + Python worker）+ `schema_version` 兼容
- **M4** 消费者接入示例 + 契约/错误语义文档
- **M5** 置信度标注策略（哪些规则可信任、哪些仅启发）

### Phase 5 — 学习闭环
- **L1** lesson→draft；**L2** draft→ 自动生成 benchmark 反例；**L3** 人工 promote（自动禁止）
- **L4** 全量回归防退化（新规则必须通过旧 benchmark）
- **L5** provenance / confidence 管理（来源可信、版本、适用边界）

### Phase 6 — 语料扩充（新顺序：预测与验证成对）
**B3 预测 → B7 验证 → B4 优化 → B6 求解 → B5 微分与随机 → B8 最优性 → B9 写作排版提交 → B10 元规则**
每批规则除 `.mdc` 外必带：source / applies+does-not-apply / confidence / 正例 / 反例 /（可执行则）checker / changelog / PR+CI trace。
（ID 从 0053 起递增。）

## 6. 规则 schema 升级（v2 示例）

```yaml
name: cumcm.verify.residual-whiteness
version: 2
status: active
domain: cumcm
stage: verify
priority: P0
confidence: high
source: { type: textbook, reference: "时间序列分析(Box-Jenkins) 第3章" }
applies_when:
  - model.family in ["ARIMA","SARIMA","state_space"]
does_not_apply_when:
  - model.family in ["deterministic","neural_network"]
checks:
  - kind: heuristic
    patterns: { suggest_check: "(残差|白噪声|Ljung-Box)" }
    confidence: low
    message: "检测到时序模型，建议验证残差白噪声"
  - kind: executable
    entrypoint: python:checks.timeseries:check_residual_whiteness
    parameters: { lag: 12, alpha: 0.05 }
    required_evidence: [test_name, statistic, p_value, sample_size]
```

## 7. 审计 / 追溯机器化

新增 `logs/runs/<task-id>/<timestamp>.json` evidence manifest：

```json
{
  "schema_version": 1,
  "task_id": "S003",
  "spec": "specs/features/S003-rule-compiler.md",
  "branch": "feat/s003-rule-compiler",
  "commit": "abc123",
  "pr": 12,
  "ci_run": 34320257613,
  "commands": [{ "command": "npm run typecheck", "exit_code": 0 }],
  "artifacts": [{ "path": "reports/spec-compile.json", "sha256": "..." }],
  "result": "pass"
}
```

CI 强制项：任务 ID 在 ROADMAP；PR 含对应 spec；新规则有正/反例；索引新鲜；evidence 合 schema；merge 后回填最终 commit/CI run。

## 8. 执行节奏与回退

- 逐阶段推进，Phase 0→1 优先（编码治理 + spec 编译器最无风险且收益高）。
- 每 Phase 一个或多个 PR；`tsc --noEmit`、`check_stdlib`、差分、benchmark 均为阻塞项。
- **回退**：双轨期间 TS 不达标即维持 Python 默认；checker 未达 precision 阈值即降级为启发式并降 confidence。
- 状态跟踪 = 本文件 + `logs/changes/` + `logs/runs/` + `task_tracker` 四方一致；CI 的 index-fresh 审计保证规则库不漂移。
