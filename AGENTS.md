# AGENTS.md — 代理约定（本仓库的规则）

本文件是**面向任何在此仓库工作的 agent** 的协议。请始终遵守；它与
`rules/cumcm/meta/` 下的元规则一致，但这里是给「写这段 stdlib 的 agent」看的，
不是给「被 stdlib 指导的建模 agent」看的。

## 0. 这个仓库是什么

一个可组合、可自学习、可回放的**数学建模提示词标准库**（rule stdlib）。核心是
`engine/`（纯 Python 引擎）+ `rules/`（`.mdc` 规则）+ `tools/`（导入/自动提交）。

## 1. 永远保持引擎可运行

任何改动后，用下面的命令确认没有回归（都在仓库根目录执行）：

```bash
python -X utf8 tools/check_utf8.py                                          # UTF-8 编码守卫
python -m unittest discover -s tests -v                                     # 单元测试（零依赖可跑）
python -m engine.index                                                      # 重建索引，验证全部规则可解析
python tools/check_stdlib.py                                                # stdlib 自审计（id/字段/正则/override/L3绑定/索引）
python -m engine.pipe read_prob model solve --domain cumcm                  # CUMCM 管道渲染
python -m engine.pipe read_prob model verify --domain mcm --track C --methods xgboost,shap  # MCM 路由渲染
python tools/mcp_server.py --check                                          # MCP 服务自检
python tools/run_mcm_demo.py                                                # MCM 端到端 MCP 演练（CP1-3 + 8/8 L3 拦截）
python -c "from engine import schema,index,pipe,learn,gate,checkpoints; print('ok')"
```

- **质量闭环**：改 `check` 门或 L3 校验器时跑全套 `unittest` + `tools/run_mcm_demo.py`；改规则库结构时 `tools/check_stdlib.py` 必须通过。
- `engine/` 与 `tools/mcp_server.py` 是纯标准库实现，**禁止引入第三方依赖**；`checks/` 遵循“纯标准库兜底 + 可选科学/PDF库增强”原则。

## 2. 规则文件约定（`rules/**/*.mdc`）

- 保持 Cursor `.mdc` 骨架：`frontmatter(description, globs)` + `# 标题` + 上下文 + `<rule>` 主块。
- `<rule>` 内必填字段：`name/stage/domain/priority/status/version/source/filters/actions/tags`。
  - `domain` 支持 `core | mcm | cumcm`（`mcm` 自动继承 `core + mcm`）。
  - `name` 必须形如 `<domain>.<stage>.<num>`（如 `core.verify.0001` / `mcm.write.0001` / `cumcm.read_prob.0001`），全局唯一。
  - `stage` 只能用 `engine/index.py:STAGES` 里的 9 个值；`priority` 只能 `P0 | P1 | P2 | P3`；`status` 只能 `active | draft | deprecated`。
- Schema v2 可选字段：
  - `scope: always | on_demand`（默认 `always`；细分算法放 `on_demand` 防上下文膨胀）。
  - `tracks: [C, D, E]`、`overrides: [core.xxx]`、`disables: [core.xxx]`、`checkpoint: CP1 | CP2 | CP3`、`evidence_required: [...]`、`executable_checks: [...]`（须对应 `checks/registry.py:CHECKERS` 已注册名）。
- **不要**手改 `rules/_index.json`——它由 `python -m engine.index` 生成，改规则后重建即可。
- 新增/修改规则后：
  1. 跑 `python -m engine.index` + `python tools/check_stdlib.py`（自动校验正则、override 目标、L3 checker 绑定与索引新鲜度）。
  2. 用 `python -m engine.pipe <stage> --domain <domain>` 检查渲染无原始正则泄露。

## 3. 自学习协议（何时沉淀/更新规则）

遵循 `cumcm.meta.0028`：

- 干预后**判断正确** → `python -m engine.learn --type success --stage <stage> --name <N> --evidence <E>`
- **判断错误** → `python -m engine.learn --type failure --stage <stage> --name <N> --evidence <E>`
- 新规则默认进 `rules/_drafts/`（`status=draft`），并写入 `logs/learn/<date>.md`。
- **不要**在没把握时用 `--apply` 直接写进正式区；promote 到 `rules/cumcm/<stage>/`
  之前需要明确的人工/代理复核。

## 4. 安全：永远不要让默认行为破坏正式规则

- 草稿与正式区分开。`--apply` / promote 是**显式加分项**，默认关闭。
- 一次「错误教训」不应该悄悄让某个 `check` 门被移除或弱化；`learn --type failure`
  只会**加** check 门、**提**优先级，不会删。
- 不要食用静默变弱的技巧（如把 `P0` 降成 `P3`、删 check、把 active 改 draft）来「让测试通过」。

## 5. 工具链怪癖（写代码时注意）

对应 `cumcm.meta.0029`，会省大量返工：

- 含**反斜杠 / 正则**的内容，优先用文件写入（如 file_editor / Write 工具），
  避免 heredoc / `printf "..."` 被吞掉一层转义。
- 若某写入被拦截，改用 `print(...)` + 重定向，或写成临时扩展名再 `mv`。
- 脚本内只用**相对路径**，不要用 `__file__` 拼绝对写路径，避免 cwd 不一致。

## 6. git / 自动提交约定

- 用 `tools/auto_commit.ps1` 提交：它保证 **stage + commit + push 到分支，绝不打 main/master**。
- 推送用 `GITHUB_PERSONAL_ACCESS_TOKEN` 鉴权；token 只在 push 时注入，推送后从 remote URL 剥离。
- **不要**直接把本地改动推到 `main`/`master`。首次建仓的初始提交除外（见 README 第七、八节）。
- 提交前先 `git status` 看清改动；不要提交 `__pycache__/`、`conversation_*`、`*.zip` 等生成物（见 `.gitignore`）。

## 7. 新增/修改文件的落位

- 引擎逻辑 → `engine/`（`schema/index/pipe/learn` + 反馈闭环内核 `gate`）。
- 手工整理的正式规则 → `rules/cumcm/<stage>/`。
- 自动生成的草稿 → `rules/_drafts/`。
- 可复用脚本 → `tools/`：
  - `ingest_docs.py`（批量导入语料→草稿）
  - `auto_commit.ps1`（自动提交/推送）
  - `mcp_server.py`（把 stdlib 暴露给其他 agent 调用的 MCP server）
  - `quality_gate.py` / `check_stdlib.py`（反馈闭环 CLI）
- 单元测试 → `tests/`（`unittest discover -s tests`）。
- 学习日志 → `logs/learn/`。
- 静态分析配置 → `sonar-project.properties`；CI → `.github/workflows/ci.yml`。
- 说明文档 → `README.md`（架构/用法）、`AGENTS.md`（本约定）。

## 8. 每轮改动务必先记录（changelog）

- 改动仓库（规则 / 引擎 / 工具 / CI / 文档）后、**提交前**，先到 `logs/changes/<日期>.md`（`YYYY-MM-DD`）追加一条：
  时间、类型（新增规则│改代码│改 CI│文档│修复）、涉及文件、原因与影响。
- 新日期就新建文件，如 `logs/changes/2026-09-09.md`；同一天多轮在同一文件里**按时间倒序**追加。
- 该日志供人工/代理审核，与 `logs/learn/`（只记 learn 生成的草稿教训）用途不同——`logs/changes/` 记录**所有**改动。
- **每条必须带可追溯字段**（保证审计/追溯闭环）：
  `验证: <命令> → <结果>；（CI）run <id> → <conclusion>` 与 `追溯: PR #<n> / merge <sha> / branch <branch-name>`。
- 审核一条链：`logs/changes/<日期>.md`（改了什么）→ `git show <merge-sha>`（实际 diff）→ `gh run view <ci-run-id>`（CI 证据）。
- 总任务与优先级见 `docs/ROADMAP.md`（每任务独立 ID：语料批 B3–B10、基础设施 I1–I4），本约定与之一致。

