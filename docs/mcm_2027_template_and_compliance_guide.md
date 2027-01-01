# 美国大学生数学建模竞赛（MCM/ICM）通用论文模板选型与合规排版全指南（2027）

> 来源整理自 Gemini 深度研究报告（`https://share.gemini.google/fahH2rDXOd6Z`），适用于 2027 年 MCM/ICM 备赛与赛日排版合规核验。
> 配套模板骨架见：
> - LaTeX (`mcmthesis` v6.3.3): [`templates/mcm/mcmthesis_2027.tex`](../templates/mcm/mcmthesis_2027.tex)
> - Typst (`mcm-scaffold` v0.2.0): [`templates/mcm/typst_mcm_scaffold_2027.typ`](../templates/mcm/typst_mcm_scaffold_2027.typ)

---

## 一、核心结论与 2027 美赛合规底线

- **首选方案**：LaTeX 文档类 **`mcmthesis`（v6.3.3）**，可通过 Overleaf 在线模板库零配置开启，也可从 CTAN 或 GitHub 获取。原生集成首页摘要页（Summary Sheet）、12pt 默认字号、顶部控制号页眉、备忘录/信件（`memo`）环境，以及适配 COMAP 生成式 AI 政策的 `\AImatter` 与 `ReportAiUse` 模块（自动将 AI 使用报告排除在正文总页数统计之外）。
- **次优替代方案**（按上手门槛从高到低）：
  1. 现代轻量级排版引擎 Typst 的 **`mcm-scaffold`（v0.2.0）**
  2. 开源实战及获奖团队整理的 **Word（`.docx`）原始模板**
  3. **Typora（Markdown）+ Pandoc** 一键导出 Word 工作流
- **2027 年两条核心合规底线**：
  1. **时间与页数**：美东时间 **2027 年 1 月 28 日 17:00 至 2 月 1 日 20:00**（折合北京时间 **1 月 29 日 6:00 至 2 月 2 日 9:00**）；全篇解决方案严格执行 **25 页硬性上限**（含摘要页、目录、正文、参考文献、备忘录/信件及附录代码），唯有附在 25 页正文之后的 **AI 使用报告（`Report on Use of AI Tools`）** 不计入 25 页上限且无页数限制。
  2. **模板停更与年份排雷**：原版 `easymcm` 已于 2023 年上半年归档并停止维护；即便使用 COMAP 官网提供的 `MCM-ICM_Summary.tex`，也必须手动修正首页年份——该源文件顶部注释虽已更新为 `2027 MCM/ICM`，但正文表格代码中的摘要页标题仍残留 **`2026`** 字样。

---

## 二、四大技术路线通用模板横向评测与获取渠道

| 模板名称 | 排版引擎 | 获取渠道与来源类型 | 版本 / 许可 / 维护状态 | 核心优势 | 关键隐患与避坑点 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`mcmthesis`（首选推荐）** | LaTeX (`pdfLaTeX` / `XeLaTeX`) | CTAN (`https://ctan.org/pkg/mcmthesis`)、GitHub (`latexstudio-org/mcmthesis`)、Overleaf 模板库 (`https://www.overleaf.com/latex/templates/latex-template-for-mcm-icm/rwgdhsxfxkwj`) | v6.3.3（2024-01-22 发布），LPPL v1.3c，`latexstudio.net` 维护 | 提供 `\mcmsetup` 统一配置面板、默认 12pt Times 风格字体、内置 `memo` 环境与代码高亮，并支持 `\AImatter` 自动隔离 AI 报告页数 | 默认 `titlepage = true` 会多占 1 页封面，须手动关闭；重复加载 `hyperref` 易触发冲突报错；需检查摘要页年份显示 |
| **`LaTeX-in-ICM-MCM`（EasyMCM 增强版）** | LaTeX | GitHub (`QTH1225/LaTeX-in-ICM-MCM`) | 开源社区维护（约 304–307 Stars） | 继承 EasyMCM 简洁直观的宏包结构，重点优化代码与图表排版，并补充美赛 AI 报告模块 | 属社区二次扩展模板，开赛前需对照官方 Summary Sheet 逐项核对页眉、字号与年份 |
| **COMAP 官方模板（合规基准）** | LaTeX / Word | COMAP 官网 (`https://www.contest.comap.com/undergraduate/contests/mcm/instructions.php` 及 `flyer/MCM-ICM_Summary.tex`) | 官方持续发布（LaTeX 源码已含 2027 注释） | 权威的 Summary Sheet 排版基准，无第三方 `.cls` 依赖，配置极简（12pt + `newtx` + `fancyhdr`） | 仅提供首页与起步框架，缺少目录美化、代码高亮、`memo` 环境与 AI 页数隔离；源码正文中仍残留 `2026`，必须手动改回 `2027` |
| **`mcm-scaffold` / `mcm-icm-typst-template`** | Typst | Typst Universe (`https://typst.app/universe/package/mcm-scaffold/`)；GitHub (`DawnEver/mcm-icm-typst-template`) | `mcm-scaffold` v0.2.0（2025-01-27，Apache-2.0）；DawnEver 版（MIT，已跟进新版 Typst 语法修复） | 极速实时编译、语法较 LaTeX 更简洁，支持 Typst Web App 云端协作或本地 CLI 一键初始化 | 生态相对较新，`mcm-scaffold` 官方页面未确认内置 `memo` 环境及 AI 页数隔离，需团队自行校验 12pt 字号与页眉总页数 |
| **开源实战/获奖 Word 模板** | Microsoft Word (`.docx`) | GitHub (`GuangLun2000/COMAP-MCM-2026`，410 Stars；`jtchen-ai/COMAP-MCM-ICM-2025`，50 Stars，含 F 奖经验笔记) | 免费开源（如 BSD-2-Clause），附带实战论文与 PPT 绘图模板 | 零代码学习成本，所见即所得，同时打包了配套的图表制作 PPT 模板与备赛笔记 | 多人合稿时容易出现样式崩坏、公式编号错乱与页眉页码串页，需严格依赖样式、MathType 与分节符 |
| **`typora-math-modeling-template-theme`** | Markdown + Pandoc → Word | GitHub (`excniesNIED/typora-math-modeling-template-theme`) | 开源社区项目，内置 `mcm-paper.css` 与 `reference-mcm.docx` | 内容与格式分离：用 Markdown 专心写作并实时预览美赛样式，一条 Pandoc 命令导出规范 `.docx` | 导出 `.docx` 后仍需在 Word 中手动补全或微调首页摘要页、分节符页眉与总页数 |

> **`easymcm` 演进说明**：早期推荐的 `xjtu-blacksmith/easymcm`（仅含 `easymcm.sty` 与 `PAPER.tex`）已于 2023 年上半年归档停止更新，原作者建议转向 `mcmthesis`。偏好 EasyMCM 风格可改用 `QTH1225/LaTeX-in-ICM-MCM`。

### 五大主流方案六维能力与合规适配矩阵

| 方案 | 副标题 / 版本 | 标准摘要页 | AI 页数隔离 | 备忘录环境 | 12pt 字号 | 云端协作 | 代码高亮 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`mcmthesis`** | LaTeX 主力全能 · v6.3.3（2024-01 更新） | 原生内置 | 原生内置 | 原生内置 | 原生内置 | 原生内置 | 原生内置 |
| **EasyMCM / 社区增强版** | LaTeX 轻量经典 · 原版 v5.2.2 停更 / 社区版持续维护 | 原生内置 | 社区扩展 | 未确认 | 手动配置 | 手动上传 | 社区扩展 |
| **Typst (`mcm-scaffold`)** | 现代标记 · 极速编译 · v0.2.0（2025-01 更新） | 原生内置 | 未确认 | 未确认 | 未确认 | 原生内置 | 支持扩展 |
| **Typora + Pandoc 工作流** | Markdown 写作 · 转 Word · 开源跨平台 / 含美赛主题 | 手动补全 | 未内置 | 未内置 | 手动配置 | 未内置 | 支持扩展 |
| **Word 获奖开源模板** | 零代码 · 开源实战范例（`COMAP-MCM-2026`） | 手动配置 | 未内置 | 未确认 | 手动核对 | 手动上传 | 未内置 |

---

## 三、2027 美赛官方格式红线与 AI 披露政策

| 规则维度 | COMAP 官方硬性要求 | 模板配置与核验要点 |
| :--- | :--- | :--- |
| **总页数上限** | 整份解决方案严格 ≤25 页（含摘要页、目录、正文、图表、参考文献、注释、附录、代码及题面要求的信件/备忘录） | 唯有文末附加的 AI 使用报告不计入 25 页且无页数限制；官方未设定最低页数要求 |
| **语言、字号与纸张** | 全篇（含摘要页）英文撰写；可读字体且不小于 12pt；纸张为 US Letter 或 A4 | 官方未限定具体页边距，官方 LaTeX 模板参考值为左 1 英寸、右 0.75 英寸、上下各 1 英寸 |
| **首页摘要页** | 必须作为单个 PDF 文件的第 1 页，严禁单独提交，且完整控制在单页以内、保持 12pt 可读字号 | 官方模板首页隐藏页眉页脚（`\thispagestyle{empty}`）；务必核实顶部标注年份为 `2027` |
| **全局顶部页眉** | 正文每一页顶部必须显示队伍控制号与页码，官方示例格式为 `Team # 0000000, Page 6 of 25` | 留意页码计数起点差异，最终以 PDF 物理总页数（不含 AI 报告）≤25 页为准 |
| **绝对匿名原则** | 任何页面均严禁出现学生姓名、指导教师姓名、学校名称或地理区域，唯一允许标识是队伍控制号 | 题面若要求信件或备忘录，严禁署真名，官方建议落款写作 `Sincerely, Team #2000000` |
| **文件格式、命名与体积** | 仅接受单个 Adobe PDF 文件；文件名严格为 **`<控制号>.pdf`**（如 `0000000.pdf`）；严禁附带程序代码、数据或软件压缩包 | 主说明与提交流程指南要求体积 `<25 MB`，但 `MCM-ICM_Tips.pdf` 写明 `<20 MB`；建议统一压缩至 **20 MB 以内** |

### 生成式 AI 使用政策（2025 年更新版）三项强制披露义务

适用范围涵盖大语言模型（ChatGPT/Claude 等）、数学软件内嵌 AI、翻译软件（如百度翻译）、代码补全工具（如 GitHub Copilot）及其他 AI 辅助技术：

1. **正文内联引用与参考文献著录（计入 25 页）**：正文对应位置内联指明模型及具体用途，并在 25 页以内的 References 中正式列出全部 AI 工具；团队须独立核验准确性与版权合规。
2. **文末追加独立《AI 使用报告》（不计入 25 页）**：在 25 页解决方案结束后另起一节，标题定为 **`Report on Use of AI Tools`**（主说明页简称 `Report on Use of AI`），并在提交表单时如实勾选声明。
3. **按工具类别执行官方记录模板**：
   - **大语言模型 / 生成式 AI**：逐条写明模型名称、版本日期、完整输入提示词（Query）及完整模型输出（Output）。
   - **翻译软件**：写明工具名称、版本日期与用途说明（如“上传中文全文翻译为英文”），无需贴全部原文。
   - **代码自动补全工具（如 GitHub Copilot）**：列明工具名称、版本日期及用于模型代码补全的说明。

---

## 四、通用论文标准结构骨架与 25 页篇幅规划

### 九大顺次模块与篇幅预算

| 顺序 | 模块 | 建议篇幅 | 页眉与页码分区 | 写作与评审要点 |
| :---: | :--- | :---: | :--- | :--- |
| 1 | **Summary Sheet（摘要页）** | 1 页（300–400 词） | 无页眉（`\thispagestyle{empty}`） | 全文定稿后最后撰写；结构：背景（1–2 句）+ 方法（2–3 句）+ 定量结论（3–4 句）+ 建议与局限（1–2 句） |
| 2 | **Table of Contents（目录）** | 0.5–1 页 | 计入 25 页上限 | 建议仅展开至二级标题（`subsection`） |
| 3 | **Section 1: Introduction（引言）** | ~2 页 | 计入 25 页上限 | `Problem Background` → `Problem Analysis` → `Our Work`，配全局工作流程图 |
| 4 | **Section 2: Assumptions and Justifications** | 0.5–1 页 | 计入 25 页上限 | 每条核心假设必须附带现实或数学合理性说明（Justification） |
| 5 | **Section 3: Notations（符号说明）** | ~0.5 页 | 计入 25 页上限 | 精选 15–20 个核心变量，用三线表列明 `Symbol`、`Definition`、`Unit` |
| 6 | **Section 4–N: Model Design, Solution & Results** | ~12 页（48%，约 4–5 页/题） | 计入 25 页上限 | 单题配比：推导 1.5p + 算法 1p + 图表结果 1p + 解读 0.5–1p；每图配自明图注与 2–3 段因果解读 |
| 7 | **Sensitivity Analysis & Stability Testing** | 2–3 页 | 计入 25 页上限 | 至少选 2 个关键输入参数/权重做扰动分析，配趋势图与稳健性讨论 |
| 8 | **Model Evaluation（优缺点与推广）** | ~1.5 页 | 计入 25 页上限 | 3–5 条优势 + 2–3 条具体技术局限 + 推广场景 |
| 9 | **Memo/Letter（按需）+ References & Appendices** | 1–2 页 + 3–4 页 | 计入 25 页上限 | 参考文献建议 ≥10 篇按首次出现顺序编号；冗长推导与核心代码移入附录 |
| — | **`Report on Use of AI Tools`（AI 报告）** | 无上限（红线之外） | 独立页码 / 停止计入总页 | 置于第 25 页红线之后，不计入 25 页上限 |

---

## 五、各技术路线排雷与配置要点

### 1. LaTeX（`mcmthesis` v6.3.3）四个排雷点
- 安装命令：`tlmgr install mcmthesis`，或在 Overleaf 点击 “Open as Template”。完整骨架见 [`templates/mcm/mcmthesis_2027.tex`](../templates/mcm/mcmthesis_2027.tex)。
1. **编译器**：纯英文默认 `pdfLaTeX`；使用特定系统字体或临时中文批注时切换 `XeLaTeX`。
2. **`hyperref` 冲突**：`mcmthesis.cls` 已预加载 `hyperref`，切勿重复 `\usepackage[...]{hyperref}`，应改用 `\hypersetup{...}`。
3. **总页数起点差异**：CTAN `mcmthesis v6.3.3`（2024-01-22）与官方 `MCM-ICM_Summary.tex` 在摘要页后会重置页码为 1；`latexstudio` 2024-01-24 更新包则从摘要页开始累计。最终务必核对 PDF 阅读器中 AI 报告之前的物理总页数 ≤ 25 页。
4. **年份核查**：编译后确认摘要页上方显示 `2027`，否则检查 `\headset` 定义或手动修正。

### 2. Typst（`mcm-scaffold` v0.2.0）初始化要点
- CLI 初始化命令：`typst init @preview/mcm-scaffold:0.2.0`，配置骨架见 [`templates/mcm/typst_mcm_scaffold_2027.typ`](../templates/mcm/typst_mcm_scaffold_2027.typ)。
- 需自行核验默认字号（12pt）、控制号与总页数页眉、以及 AI 报告页码剥离（可借鉴 `DawnEver/mcm-icm-typst-template` 的 `template.typ` 与 `appendices.typ` 中基于 `context` 的页码控制范例）。

### 3. Word 与 Markdown 团队专业排版规范
1. **样式面板锁定**：`Times New Roman, 12pt` 与一至三级标题样式，使用 Word 自动目录。
2. **公式编号与引用**：配合 MathType 使用“右编号公式”、“插入引用”与“章分隔符”，支持按章自动编号与全篇更新。
3. **三线表与图注**：仅保留顶线、栏目线与底线；坚持“表题置顶、图注置底”。
4. **三段式分节符**：摘要页末尾与第 25 页附录末尾各插“下一页分节符”，取消页眉“链接到前一节”，实现第 1 页无页眉、第 2–25 页显示 `Team # 0000000, Page X of Y`、AI 报告独立编排。

---

## 六、提交前十大合规红线自检清单

### 01 格式与页数
- [ ] **[一票否决红线] 总页数红线**：正文含摘要页、目录、信件/备忘录、参考文献、注释、代码与附录严格 ≤ 25 页（文末 `Report on Use of AI Tools` 不计入）。
- [ ] **[规范硬要求] 摘要页合规**：位于 PDF 第 1 页且严格单页，不可单独提交；确认顶部年份已修改为 `2027`，并已替换选题字母与控制号。
- [ ] **[规范硬要求] 字号与纸张**：全篇（含摘要页）英文撰写，正文 ≥ 12pt 清晰可读字号，纸张为 A4 或 US Letter。
- [ ] **[规范硬要求] 全局页眉**：正文每页顶部标注队伍控制号与页码（如 `Team # 0000000, Page 6 of 25`），连贯无误。

### 02 匿名与原创
- [ ] **[一票否决红线] 全文绝对匿名**：正文、图表、页眉页脚及备忘录/信件落款处均无队员姓名、指导教师、学校名称或地区，仅保留控制号（信件落款建议 `Sincerely, Team #0000000`）。
- [ ] **[一票否决红线] 原创与引用核查**：无抄袭，赛中未求助队外人员或于社交媒体讨论；外部数据、图表、文献及 AI 生成内容出处均已规范标注并核验准确性。

### 03 AI 披露与提交
- [ ] **[一票否决红线] AI 政策完整披露**：若使用含翻译软件、Copilot 代码补全或大语言模型在内的 AI 工具，正文须内联注明模型与用途、参考文献表完整著录，并在 25 页后附加不限页数的 `Report on Use of AI Tools`。
- [ ] **[一票否决红线] 文件格式与命名**：合并为单个未损坏 Adobe PDF，严格命名为 `<控制号>.pdf`（如 `0000000.pdf`），不附加独立代码包、数据库或程序文件。
- [ ] **[一票否决红线] 文件体积安全线**：统一压缩至 **`< 20 MB`**（兼顾主说明 `< 25 MB` 与 `MCM-ICM_Tips.pdf` `< 20 MB` 要求）。
- [ ] **[规范硬要求] 表单精准提交**：在 `forms.comap.org` 逐项核对控制号、Advisor ID、选题字母与 AI 使用声明（Yes/No）后仅提交一次；切勿多选题提交或重复通过邮件发送。

### 官方提交与核实入口
- **在线提交入口**：`https://forms.comap.org/241335097294056`（备好 Team Control Number、Advisor ID Number 及选题字母；提交后无邮件确认回执，切勿再向官方邮箱补发文件）
- **指导教师接收核实入口**：`https://www.contest.comap.com/undergraduate/contests/mcm/login.php`
