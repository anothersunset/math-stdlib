# ✨ Math Modeling Agent — Rule Stdlib (v2 · MCM/ICM + CUMCM)

一套「可组合、可自学习、可回放、**反校验剧场**」的数学建模提示词与校验标准库。支持 **三层继承架构**（`core` 通用内核 + `mcm` 美赛 MCM/ICM C/D/E 实战层 + `cumcm` 国赛兼容层），把建模全过程拆成 9 个流水线阶段（stage）+ **3 个硬阻断人机检查点（CP1/CP2/CP3）**，通过 **MCP Server（14 工具）+ 13 个 L3 可执行校验器** 杜绝大模型手编数字与口头“已验证”。

核心能力：

- **三层继承与动态路由（防 24k 提示词膨胀）**：`domain="mcm"` 自动合并 `core + mcm` 并执行 `overrides`/`disables`；规则分 `scope: always`（常驻红线）与 `scope: on_demand`（按 `track=C|D|E` 与 `methods=[...]` 按需加载 24 个细分算法模块）；渲染器**彻底隐藏原始正则**并输出 `Bad -> Good` 正反例与字符预算折叠。
- **打破“校验剧场”（三层门禁 + 数字同源 + 图表 Visual QA）**：
  - **L1 硬合规**：匿名扫描、断链 `\ref`、TODO/`??`、PNG 位图误插、严禁大段源码、**从严 ≤25 页总 PDF 上限（含 AI Use Report）**。
  - **L2 证据协议**：`evidence_manifest` 核验（无代码运行日志不放行）。
  - **L3 可执行校验器（13 个，纯标准库兜底 + 可选 scipy/pypdf/pdfinfo 增强）**：`verify_paper_numbers`（`metrics.json`/`numbers.tex` ↔ 论文数字同源）、`mcm_tex_compliance`、`figure_quality`（绘图脚本 AST + PDF `/MediaBox` 1:1 物理宽度（支持 `FlateDecode` 压缩对象流解析）与伪矢量审计 + LaTeX 图表断链核验）、`pdf_limits`、`cv_leakage_and_metrics`、`ahp_consistency`、`optimization_feasibility`、`network_metrics`、`sensitivity_completeness`、`residual_whiteness`（真 Ljung-Box Q + 卡方 p 值）、`weights_sum`、`probabilities_sum`、`scores_range`。
- **Human-in-the-Loop 3 检查点硬阻断**：`CP1`（选题/候选模型对比/假设理由）→ `CP2`（`metrics.json` + 代码日志 + L3 实跑 + 灵敏度）→ `CP3`（数字同源 + LaTeX 匿名/矢量图/AI 报告 + `figure_quality` 与 6 点 Visual QA + ≤25 页）。
- **美赛 7 维盲审评委引擎 & 双轨硬封顶**：[`benchmarks/mcm_rubric.json`](benchmarks/mcm_rubric.json) + `engine/judge.py` 提供 COMAP 7 维 100 分制评分标准、5 条开放题真伪判据、单篇/双盲 A/B 评委 Prompt 一键生成、**任意硬门禁失败封顶 54 分（S 档）**、Top-3 提分杠杆修改清单与 `learn_lesson` 闭环联动。
- **开箱即用美赛 O/F 级起步包（v3 出版视觉体系）**：[`templates/mcm/`](templates/mcm/README.md) 提供可直接过 CP3 的英文 `main.tex`（含 3 阶段视觉卡片式 Policy Memo）、`numbers.tex`、`sync_metrics.py`、**3 套低饱和出版级主题引擎** `plot_style.py`（`nordic_slate` / `editorial_steel` / `botanical_sage`，全篇锁一主题 + STIX 衬线排版 + 1:1 物理印刷宽度）、**12 类绘图模板** `charts.py`（6 类 Track C/D/E 核心图 + 6 类情境耦合复合图：阶段色带堆叠策略、MILP 决策选框热力图、双轴软底+局部放大 Inset、24h 甘特+双轴响应、1×3 同步实体仪表板、雷达+2D 设计曲面）、原生 TikZ 嵌缩略图总览蓝图 `fig1_blueprint.tex` 与菱形分支算法流程图 `fig_algorithm_flow.tex`、Visual QA 预览脚本 `render_fig_previews.py` 与赛日一键启动手册 `AGENT_BOOTSTRAP.md`。
- **零回归兼容 CUMCM**：保留并修复 `rules/cumcm/`（67 条）与全部国赛单测。

---

## 一、仓库结构

```
.
├── engine/                    # 规则引擎（纯 Python 标准库，零第三方依赖）
│   ├── schema.py              # Schema v2 解析 / 校验 / 无正则预算提示词编译器
│   ├── index.py               # 构建 & 查询 rules/_index.json（含 core+mcm 继承与 track/method 路由）
│   ├── pipe.py                # Unix 管道式组合（支持 --domain mcm --track C --methods ... --max-chars）
│   ├── learn.py               # 自学习循环（安全 draft 优先、保护 P0 不降级、校验正则）
│   ├── gate.py                # L1 静态门 + stdlib 全量自审计（含正则/override/L3 绑定校验）
│   ├── checkpoints.py         # CP1 / CP2 / CP3 硬阻断检查点引擎（含 figure_quality + Visual QA）
│   └── judge.py               # 美赛 7 维盲审 Prompt 编译器 + 双轨硬封顶评分引擎
├── checks/                    # L3 可执行校验层（13 个检查器，纯标准库兜底 + 可选科学/PDF增强）
│   ├── basic.py               # weights_sum / probabilities_sum / scores_range / residual_whiteness (Ljung-Box Q)
│   ├── modeling.py            # ahp_consistency / optimization_feasibility / cv_leakage_and_metrics / network_metrics / sensitivity_completeness
│   ├── paper.py               # verify_paper_numbers / mcm_tex_compliance / pdf_limits (strict <=25p)
│   ├── figures.py             # figure_quality（脚本 AST + PDF MediaBox 物理尺寸/伪矢量 + LaTeX 图表引用核验）
│   └── registry.py            # 注册表 + Q5 适用性判定 + 统一调度
├── rules/                     # 124 条正式规则
│   ├── _index.json            # 由 python -m engine.index 生成
│   ├── _drafts/               # 草稿规则（status=draft，默认不进入生产渲染）
│   ├── core/<stage>/          # 跨赛事通用内核 + C/D/E 细分算法百科（39 条）
│   ├── mcm/<stage>/           # 美赛 MCM/ICM 全英文实战与 O 奖升维规则（18 条）
│   └── cumcm/<stage>/         # 中国国赛 CUMCM 正式规则（67 条）
├── benchmarks/
│   ├── mcm_rubric.json        # 美赛 7 维 100 分制 Rubric + 5 条真伪判据 + C/D/E 升维清单
│   └── rubric.json            # 国赛 5 维 Rubric
├── templates/mcm/             # 美赛起步包（main.tex / numbers.tex / sync_metrics.py / plot_style.py(3主题) / charts.py(12类图) / fig1_blueprint.tex / fig_algorithm_flow.tex / fig1_framework.tex|.dot / render_fig_previews.py / AGENT_BOOTSTRAP.md）
├── tools/
│   ├── mcp_server.py          # MCP stdio server（14 个工具，纯标准库 JSON-RPC 2.0）
│   ├── score_mcm.py           # 美赛盲审 Prompt 生成与双轨评分 CLI
│   ├── run_mcm_demo.py        # MCM/ICM 端到端 MCP 演练（9 阶段 + CP1/2/3 + 9/9 L3 + 盲审打分）
│   ├── run_e2e_demo.py        # CUMCM 2023B 端到端 MCP 演练
│   ├── quality_gate.py        # L1 质量门 CLI
│   ├── check_stdlib.py        # 规则库自审计 CLI
│   ├── check_utf8.py          # 全仓 UTF-8 编码守卫
│   └── ingest_docs.py         # 语料切分草稿导入
├── tests/                     # 单元测试套件（零依赖可跑）
├── specs/contracts/           # evidence.schema.json & result.schema.json
├── logs/                      # changes/（全改动可追溯日志）& learn/（自学习日志）
└── .github/workflows/ci.yml   # CI：UTF-8 + 单测 + 审计 + CUMCM/MCM 冒烟 + MCP E2E
```

### 美赛实战快速上手（MCM/ICM Tracks C / D / E）

```bash
# 1. 编译 Track C 建模阶段指引（自动合并 core + mcm，按需加载 xgboost/shap/conformal）
python -m engine.pipe model --domain mcm --track C --methods xgboost,shap,conformal

# 2. 编译 Track D / E 指引
python -m engine.pipe model --domain mcm --track D --methods milp,network,resilience
python -m engine.pipe model write --domain mcm --track E --methods ahp,topsis,policy,memo

# 3. 跑通美赛端到端 MCP 演练（9 阶段 + CP1/CP2/CP3 硬阻断 + 9/9 L3 拦截 + 盲审硬封顶）
python tools/run_mcm_demo.py

# 4. 同步 solver metrics.json -> LaTeX numbers.tex 宏
python templates/mcm/sync_metrics.py --metrics artifacts/metrics.json --out paper/numbers.tex

# 5. 图表 L3 硬审计 + 生成 200-dpi Visual QA 预览图
python templates/mcm/render_fig_previews.py --figures figures --out artifacts/fig_previews --scripts src/make_figures.py --tex paper/main.tex

# 6. 生成独立盲审评委 Prompt（单篇 / 双盲 A/B 对比）并打分
python tools/score_mcm.py --prompt --track C --mode single
python tools/score_mcm.py --prompt --track E --mode ab_blind --require-memo
python tools/score_mcm.py --score judge_output.json --out benchmarks/results/mock_scorecard.json
```

## 二、规则格式（`.mdc`，Cursor 风格）

`rules/cumcm/<stage>/<name>.mdc`，包含 `frontmatter` + `<rule>` 主块：

```markdown
---
description: 一句话摘要
globs: *.py,*.tex,*.md
---

# 简短标题

2–3 句上下文：为什么 / 何时应用。

<rule>
name: cumcm.read_prob.0001
description: 展开的摘要
status: active            # active | draft | deprecated
domain: cumcm
stage: read_prob          # 所属流水线阶段
priority: P1              # P0 关键 | P1 高 | P2 普通 | P3 锦上添花
version: 1
source: 总纲_3.1_读题
filters:
  - type: event           # 触发条件：event | context
    pattern: read_prob
actions:
  - type: instruct        # 指引：应执行的指令
    bullet: |
      逐句读题面，把每一问的「已知 / 求 / 约束 / 交付」写成清单。
  - type: check           # 校验门：不满足则报错
    pass_pattern: 已知.*求.*约束.*交付
    fail_pattern: 已知|求|约束|交付.*(缺失|未列)
    message: 问题清单不完整，先补齐四要素再动手。
examples:
  - input: |
      一问要求设计航线使覆盖最深，只写'求航线'
    output: |
      已知：测线几何/覆盖规则；求：航线参数；约束：重叠率、地形限制
tags: [cumcm, read_prob, checklist]
</rule>
```

引擎只需要 `id/stage/domain/priority/tags/title/description/status/version/source`
以及原始的 `filters/actions`；`actions` 返回为 dict 列表，`pipe.py` 据此渲染
`instruct`（指引）或 `check`（校验门）。

## 三、引擎模块

### `schema.py` — 解析 / 校验 / 渲染
- `parse_rule(text, path) -> Rule`：解析 `.mdc` 为结构体。
- `validate(rule) -> [errors]`：校验是否缺 `name/stage/priority/actions`。
- `render_context(rules, stage_label=...) -> str`：把规则渲染成代理指令块；
  `instruct` 变成「应执行」，`check` 变成「校验门（不满足则…）」。
- `load(path) -> Rule`。

### `index.py` — 索引层
- `build(include_drafts=True)`：递归扫描 `rules/**/*.mdc` → 写 `rules/_index.json`。
- `query(stage, domain, priority, status, tags, text, include_drafts)`：按维度过滤，
  `priority` 表示「至少该优先级」，多 tag 为 OR。稳定排序：阶段序 → 优先级 → version 降序。
- `stats()`：按 stage / status 统计。

### `pipe.py` — Unix 管道组合
把规则按 `stage` 组成上下文块，支持 stdin/stdout 链式传递，作为代理的阶段提示。

```bash
# 单进程链式
python -m engine.pipe read_prob model solve --domain cumcm

# 列出可用阶段
python -m engine.pipe --stages-only

# OS 级管道：每个阶段一个进程，上下文经 stdin 逐级累加
python -m engine.pipe read_prob < task.txt ^
  | python -m engine.pipe model ^
  | python -m engine.pipe solve ^
  | python -m engine.pipe submit
```

### `learn.py` — 自学习循环
把一次正确/错误干预提炼为规则。**默认安全**：新/更新规则落在
`rules/_drafts/`（status=draft），并写入 `logs/learn/<date>.md`；只有
`--apply` 才会写进正式区。避免一次错误教训悄悄削弱 stdlib。

```bash
# 正确做法 → 沉淀为规则（进草稿）
python -m engine.learn --type success --stage verify `
  --name "独立校验-多算法路径" --evidence "用解析式复核数值射线扫描，偏差<1e-10"

# 错误判断 → 强化规则（提优先级 + 加 check 门）
python -m engine.learn --type failure --stage optimality `
  --name "下界必给" --evidence "把预算内最优写成全局最优，缺少下界"

# 直接写进正式区（需人工/代理复核确认）
python -m engine.learn --type success --stage verify --name X --evidence Y --apply
```

### `gate.py` — 输出质量门 + stdlib 自审计（反馈闭环内核）
- `quality_gate(text, *, stage, domain, min_priority, include_drafts)`：把每条的
  `check` 门（`pass_pattern` / `fail_pattern`）对目标文本逐条静态分析，得出
  `pass / missing / violation`。**它不跑模型**，只审你产出的文本，质量可控。
- `audit()`：审计规则库本身（解析、必填、id 唯一、stage/priority/status 合法、
  `_index.json` 是否新鲜），是 stdlib 自己的 SonarQube 式门。
- `rebuild_index_if_needed()`：当索引过期时自动重建。

```bash
python tools/quality_gate.py --file result.txt --stage verify     # 审产出物
python tools/check_stdlib.py                                      # 审规则库
python tools/check_stdlib.py --fix                                # 先重建索引再审计
```

## 四、流水线阶段

阶段固定顺序（见 `engine/index.py:STAGES`）：

| stage       | 中文阶段       |
|-------------|----------------|
| read_prob   | 读题/问题解析  |
| model       | 建模           |
| solve       | 求解           |
| verify      | 独立校验       |
| optimality  | 最优性/分级表述|
| write       | 写作/摘要      |
| typeset     | 排版/LaTeX     |
| submit      | 提交/合规      |
| meta        | 元规则/自省    |

## 五、自学习协议

对应 `cumcm.meta.0028`：

1. **判断正确** → `learn --type success`：把该做法沉淀为一条规则 / 更新已有规则。
2. **判断错误** → `learn --type failure`：立即强化（提优先级 + 加 check 门）。
3. 新规则默认进 `_drafts/`，人/代理复核后 **promote** 到正式区。
4. 每次学习写入 `logs/learn/<date>.md`。

## 六、自动提交流程

`tools/auto_commit.ps1`：stage + commit + push 到**分支**（绝不打 main/master），
用 `GITHUB_PERSONAL_ACCESS_TOKEN` 鉴权，输出 PR 链接。

```powershell
# 仅本地 stage + commit，输出指引
.\tools\auto_commit.ps1 -Message "add ingest tool + README"

# 提交并推送（需已设 remote + token）
.\tools\auto_commit.ps1 -Message "..." -YesPush
```

无 remote / 无 token 时脚本会给出建库与推送的步骤。token 仅在 push 时注入，
随后从 remote URL 剥离，不落盘。

## 七、通往千条规则：文档批量导入

`tools/ingest_docs.py` 把 `_docs/*.md` 语料按标题切分成 `.mdc` **草稿**规则，
放到 `rules/_drafts/`，供人工/代理复核后 promote。这是「从几十条到几千条」的引导机制。

```bash
python tools/ingest_docs.py                       # 全部 → rules/_drafts/
python tools/ingest_docs.py --stage verify --limit 20
python tools/ingest_docs.py --dry-run             # 只预览，不落盘
```

草稿统一 `status=draft`，不会静默削弱正式规则；质量把关交给人工 review。

## 八、被其他 agent 调用（MCP）

`tools/mcp_server.py` 是**纯标准库**实现的 MCP stdio server，用 newline 分隔的
JSON-RPC 2.0 与宿主动话，**无需安装任何第三方包、无需开发端口**。Claude Code、
Codex 以及任何支持 MCP 的 agent 都能把 stdlib 当作工具集直接调用。

暴露的工具（共 14 个）：

| 工具 | 作用 |
|------|------|
| `get_stage_guidance` | 按 domain（`mcm`/`cumcm`/`core`）、`track`（C/D/E）、`methods`、字符预算编译无正则阶段指令块 |
| `query_rules` | 按 domain/stage/track/scope/checkpoint/priority/tags/text 查询规则 |
| `run_quality_gate` | L1 静态质量门分析 |
| `run_stage_audit` | 阶段级 L1 + L2 `evidence_manifest` + L3 组合审计 |
| `check_applicability` | Q5 判定 12 个 L3 校验器的适用性与必填输入字段 |
| `run_executable_check` | 执行单个 L3 可执行数学/论文校验器并返回符合 schema 的证据 JSON |
| `verify_paper_numbers` | 数字同源校验（`metrics.json`/`numbers.tex` ↔ 论文声明） |
| `check_mcm_compliance` | 一键跑美赛 LaTeX 硬合规（匿名/断链/矢量图/AI报告）+ 严格 ≤25 页 PDF 校验 |
| `get_checkpoint_card` | 获取 CP1 / CP2 / CP3 人机检查点决策卡与赛道审稿问题 |
| `evaluate_checkpoint` | 硬阻断评估 CP1 / CP2 / CP3（直接实跑绑定 L3 校验器，缺日志/失败即 `blocked`） |
| `get_judge_rubric` | 获取美赛 7 维评分表、5 条真伪判据与可直接粘贴的空白上下文盲审 Prompt（`single` / `ab_blind`） |
| `score_mcm_report` | 双轨打分（原始分 + 硬门禁 54 分封顶有效分）、奖项档位、Top-3 提分修改清单与 `learn_lesson` 建议 |
| `learn_lesson` | 记录成功/失败教训为草稿规则（保护 P0 不降级、校验正则合法性） |
| `stdlib_stats` | 按 domain/stage/status 统计规则并运行规则库自审计 |

- **Claude Code**：仓库根目录已有 `.mcp.json`，`claude` 会自动加载；也可手动
  `claude mcp add stdlib -- python tools/mcp_server.py`。
- **Codex**：在 `~/.codex/config.toml` 加：
  ```toml
  [mcp_servers.stdlib]
  command = "python"
  args = ["tools/mcp_server.py"]
  ```
- **本地快速自测**：`python tools/mcp_server.py --list-tools`，或把它接到任何
  MCP 客户端（VS Code 的 MCP 集成、Claude Desktop 等）皆可。

## 九、质量反馈闭环（让质量完全可控）

不依赖模型自评，而是用「测试 + 静态分析」锁死质量，分两层：

1. **模型产出的质量（规则级静态分析）**：`tools/quality_gate.py` 把产物文本
   逐条过 `check` 门，得出 `pass / missing / violation`。这是对 agent 输出做的
   「静态分析」，你控制规则，就控制了质量标准。
   ```bash
   python tools/quality_gate.py --file answer.md --stage verify
   python tools/quality_gate.py --file result.txt --min-priority P0
   ```
2. **规则库本身的质量 + 代码质量**：
   ```bash
   python -m unittest discover -s tests -v     # 引擎/门/自学习 单元测试
   python tools/check_stdlib.py                # stdlib 自审计（id 唯一、字段合法、索引新鲜）
   ```
3. **SonarCloud（面向 Python 代码的静态分析）**：`sonar-project.properties` 已就绪（
   Host = `https://sonarcloud.io`）。CI 用 `SonarSource/sonarcloud-github-action@v2`
   （见 `.github/workflows/ci.yml`，需在 GitHub 仓库配 `SONAR_TOKEN` secret，并把
   `sonar-project.properties` 里的 `sonar.organization` 填成你的 SonarCloud 组织 key）。

CI（`.github/workflows/ci.yml`）默认跑：`unittest` → `check_stdlib` →
`quality_gate` 冒烟；SonarCloud 作为可选步骤，配好 `SONAR_TOKEN` 后即启用。

## 十、快速上手

```bash
# 1. 构建索引
python -m engine.index

# 2. 管道渲染（给代理的提示块）
python -m engine.pipe read_prob model solve --domain cumcm

# 3. 学习一条经验
python -m engine.learn --type success --stage verify --name X --evidence Y

# 4. 批量导入草稿
python tools/ingest_docs.py --dry-run
```

> 环境：Python 3.10+（使用 3.12 验证）。无第三方依赖，直接 `python -m engine.*` 运行。
