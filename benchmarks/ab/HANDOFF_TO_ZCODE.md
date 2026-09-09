# zcode 任务书 —— A2：论文质量 A/B 基准（glm-5.3-flash）

> 你（zcode）的任务：执行并完成本文件定义的 A/B 基准。先完整读完本文件再动手。

## 1. 代码在哪

- 本地路径：`C:\Users\anoth\workspace\project\4beccf1700e043859b90688663590bac`
- 远程：`https://github.com/anothersunset/math-stdlib`（main 分支，HEAD ≥ `020c321`）
- 若你本地没有该目录：`git clone https://github.com/anothersunset/math-stdlib.git` 后进入仓库根目录操作。

## 2. 背景（已完成，不要重做）

规则标准库已交付：62 条规则、MCP 工具、L1 gate（含 `type: text` 适用性）、L3 checkers。
ROADMAP 六项指标中已实测达成两项：阶段覆盖 9/9、L3 拦截 4/0（证据在 `demo/e2e_2023B/`）。
**本任务只做最后一项：论文质量 A/B 对分。**

## 3. 只读输入（不要修改这些文件）

| 路径 | 内容 |
|---|---|
| `benchmarks/ab/problem_2023B.md` | 2023B 真题原文（两次运行共用，禁止改动题目） |
| `benchmarks/ab/prompt_without_stdlib.md` | 无 stdlib 臂的完整 prompt（原样使用） |
| `benchmarks/ab/prompt_with_stdlib.md` | 有 stdlib 臂的完整 prompt（原样使用，含 21.4KB 规则指导包） |
| `benchmarks/rubric.json` | 评分标准：5 维 × 0–4 分，权重 0.15/0.20/0.25/0.25/0.15 |
| `benchmarks/baseline.json` | 基线记录，其中的 `paper_ab` 待你回填 |

## 4. 你要创建/修改的文件

**创建：**
| 路径 | 内容要求 |
|---|---|
| `benchmarks/ab/runs/without_stdlib.md` | 无 stdlib 臂的原始完整输出（逐字保存，禁止润色） |
| `benchmarks/ab/runs/with_stdlib.md` | 有 stdlib 臂的原始完整输出（逐字保存，禁止润色） |
| `benchmarks/ab_result_glm-5.3-flash.json` | 评分结果，schema 见 §6 |

**修改：**
| 路径 | 改什么 |
|---|---|
| `benchmarks/baseline.json` | `paper_ab` 的 null 字段填实测分与 delta；`note` 更新 |
| `docs/ROADMAP.md` | 指标表「论文质量分（A/B）」行 → 实测结果 + 指向结果 JSON |
| `logs/changes/2026-09-09.md` | 顶部新增条目（模板见 §7） |

## 5. 执行步骤

1. 用 **glm-5.3-flash**、全新上下文，把 `prompt_without_stdlib.md` 原文发给模型，
   把模型输出逐字存入 `runs/without_stdlib.md`。
2. **等待 ≥ 3 分钟**（智谱账户限流冷却；并行或连续快速请求会触发
   `LLMRateLimitError: 您的账户已达到速率限制`）。若遇到该错误：等 3 分钟重试同一臂。
3. 再用**另一个全新上下文**（第二臂不得看到第一臂任何内容），
   把 `prompt_with_stdlib.md` 原文发给模型，输出存入 `runs/with_stdlib.md`。
4. 匿名评分：把两份输出随机标为 Paper A / Paper B（自己记住对应关系但先不看），
   按 `rubric.json` 逐维打 0–4 分，**每一维必须引用被评文本原句作为 evidence**，
   加权和 ×25 归一到 0–100。评完再揭示对应关系写入结果。
5. 写 `benchmarks/ab_result_glm-5.3-flash.json`，回填 baseline / ROADMAP / changelog。
6. 自检（§8）通过后：建分支 → 提交 → push → 开 PR → CI 绿 → squash 合并 →
   在 changelog 条目回填 PR 号与 merge SHA。

## 6. 结果 JSON schema（示例，字段名照抄）

```json
{
  "schema_version": 1,
  "date": "2026-09-09",
  "model": "openai/glm-5.3-flash",
  "problem": "2023B",
  "protocol": "same problem, two fresh contexts, serial runs with cooldown, blind rubric scoring",
  "runs": {
    "without_stdlib": {"file": "benchmarks/ab/runs/without_stdlib.md", "chars": 0, "finished_at": ""},
    "with_stdlib": {"file": "benchmarks/ab/runs/with_stdlib.md", "chars": 0, "finished_at": ""}
  },
  "scores": {
    "without_stdlib": {
      "abstract": {"score": 0, "evidence": "引用原句"},
      "model_choice": {"score": 0, "evidence": "引用原句"},
      "solution_rigor": {"score": 0, "evidence": "引用原句"},
      "verification": {"score": 0, "evidence": "引用原句"},
      "expression": {"score": 0, "evidence": "引用原句"},
      "total_0_100": 0
    },
    "with_stdlib": {"同上五维结构": "见 rubric.json weights"},
    "delta_0_100": 0
  },
  "notes": "限制与异常如实记录；失败维度记 null 并说明原因"
}
```

## 7. changelog 条目模板（插入 `logs/changes/2026-09-09.md` 顶部）

```
## 2026-09-09 HH:MMZ — A2 论文质量 A/B（glm-5.3-flash，zcode 执行）
- **协议**: 同题两臂串行、盲评、rubric 5 维加权归一 0–100
- **结果**: with_stdlib XX.X / without_stdlib XX.X / delta +XX.X（证据见 benchmarks/ab_result_glm-5.3-flash.json）
- **异常**: （限流重试次数/失败臂，无则写"无"）
- **追溯**: （PR 合并后回填 PR 号 + SHA）
- **状态**: done / partial（如某臂失败）
```

## 8. 提交前自检（全部通过才开 PR）

- `python -X utf8 -m unittest discover -s tests` → 55 passed
- `python -X utf8 tools/check_utf8.py --quiet` → 0 ERR
- `python -X utf8 tools/check_stdlib.py` → OK
- `python -c "import json;json.load(open('benchmarks/ab_result_glm-5.3-flash.json',encoding='utf-8'))"` → 不抛异常
- 各维分数 ∈ [0,4]；runs/ 两文件非空且与模型输出一致

## 9. 禁止事项

- 禁止并行跑两臂（会触发智谱限流）。
- 禁止修改题目、prompt 文件或 rubric 权重。
- 禁止编造输出或分数；失败就如实记 null + 原因。
- 禁止把两次输出互相"取长补短"后合并。
