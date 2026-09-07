# ✨ Math Modeling Agent — Rule Stdlib

一套「可组合、可自学习、可回放」的数学建模提示词（rule）标准库。它以
Cursor 的 `.mdc` 规则格式为骨架，把建模全过程拆成 9 个流水线阶段（stage），
每个阶段由若干 `P0–P3` 优先级的规则组成。规则可以像 Unix 管道一样前后衔接：
上游阶段产出的指令上下文被下游阶段依次累加，最终渲染成一段可执行的代理指令块。

设计目标（对应原始需求）：

- **stdlib**：把数千条建模提示规则沉淀下来，越用越多、越用越准。
- **Unix 管道组合**：`read_prob | model | solve | ... | submit`，按阶段链接。
- **自学习**：干预后判断正确 → 沉淀/更新一条规则；判断错误 → 立刻强化对应规则。
- **自动提交**：每次成功实现需求后自动 commit + push 到分支（不打 main），
  用 access token 鉴权，并输出 PR 指引。

---

## 一、仓库结构

```
.
├── engine/                    # 规则引擎（纯 Python，无第三方依赖）
│   ├── schema.py              # 解析 / 校验 / 渲染 .mdc 规则
│   ├── index.py               # 构建 & 查询 rules/_index.json
│   ├── pipe.py                # Unix 管道式组合（按阶段链接、串联上下文）
│   └── learn.py               # 自学习循环（正确/错误 → 规则）
├── rules/
│   ├── _index.json            # 由 index.build() 生成的查找索引
│   ├── _drafts/               # 草稿规则（status=draft，待 review 后 promote）
│   └── cumcm/<stage>/         # 正式规则（status=active，9 个阶段目录）
├── tools/
│   ├── ingest_docs.py         # 批量把 doc 语料按标题切分成草稿规则
│   └── auto_commit.ps1        # 自动 stage + commit + push（分支）+ PR 指引
├── logs/
│   └── learn/<date>.md        # 自学习日志（每次 learn 都会追加）
├── _docs/                     # 从 CUMCM 资料包提取的 md 语料（ingest 的输入源）
├── extracted_cumcm/           # CUMCM 资料包解压目录
├── _bootstrap_seed.py         # 一次性种子生成器（已运行，.mdc 成为唯一事实源）
├── README.md
└── AGENTS.md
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

## 八、快速上手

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
