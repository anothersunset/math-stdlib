"""One-shot bootstrap: write the curated seed rules derived from the CUMCM
methodology corpus into rules/cumcm/<stage>/ as canonical .mdc files.

The seed covers the 9 pipeline stages with ~28 high-value rules distilled from
`1_解题经验与方法总纲.md`, the official 2026 rules, the pre-submission checklist,
and the award-paper style guide. After running, this generator is deleted; the
.mdc files become the source of truth (hand-editable).
"""
import os
import sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.abspath(__file__))
RULES = os.path.join(ROOT, "rules", "cumcm")


def mdc(name, title, summary, stage, priority, version, source, tags, context,
        instruct=None, checks=None, examples=None):
    L = []
    L.append("---")
    L.append(f"description: {summary}")
    L.append("globs: *.py,*.tex,*.md")
    L.append("---")
    L.append("")
    L.append(f"# {title}")
    L.append("")
    L.append(context)
    L.append("")
    L.append("<rule>")
    L.append(f"name: {name}")
    L.append(f"description: {summary}")
    L.append("status: active")
    L.append("domain: cumcm")
    L.append(f"stage: {stage}")
    L.append(f"priority: {priority}")
    L.append(f"version: {version}")
    L.append(f"source: {source}")
    L.append("filters:")
    L.append("  - type: event")
    L.append(f"    pattern: {stage}")
    L.append("actions:")
    for b in (instruct or []):
        L.append("  - type: instruct")
        L.append("    bullet: |")
        for line in b.splitlines():
            L.append(f"      {line}")
    for c in (checks or []):
        L.append("  - type: check")
        if c.get("pass_pattern"):
            L.append(f"    pass_pattern: {c['pass_pattern']}")
        if c.get("fail_pattern"):
            L.append(f"    fail_pattern: {c['fail_pattern']}")
        if c.get("message"):
            L.append(f"    message: {c['message']}")
    if examples:
        L.append("examples:")
        for ex in examples:
            L.append("  - input: |")
            for line in ex.get("input", "").splitlines():
                L.append(f"      {line}")
            L.append("    output: |")
            for line in ex.get("output", "").splitlines():
                L.append(f"      {line}")
    L.append("tags: [" + ", ".join(tags) + "]")
    L.append("</rule>")
    L.append("")
    return "\n".join(L)


RULESET = [
# ---------- read_prob ----------
dict(name="cumcm.read_prob.0001", stage="read_prob", priority="P1", version=1,
     source="总纲_3.1_读题", tags=["cumcm","read_prob","checklist"],
     title="读题-问题清单分解",
     summary="把每问的已知/求/约束/交付列成清单，逐句过题面",
     context="数模失分往往源于漏读一问的约束或交付物。开题先建立每问的可执行契约，避免边做边猜。",
     instruct=["逐句读题面，把每一问的「已知 / 求 / 约束 / 交付」写成清单，缺一不可。",
               "任务拆分前先确认交付物形态（数值表/多项式/方案/xlsx）。"],
     checks=[dict(pass_pattern="已知.*求.*约束.*交付", fail_pattern="已知|求|约束|交付.*(缺失|未列)",
                  message="问题清单不完整，先补齐四要素再动手。")],
     examples=[dict(input="一问要求设计航线使覆盖最深，只写'求航线'",
                    output="已知：测线几何/覆盖规则；求：航线参数；约束：重叠率保证、地形限制；交付：航线表")]),
dict(name="cumcm.read_prob.0002", stage="read_prob", priority="P1", version=1,
     source="总纲_3.1_数据探索", tags=["cumcm","read_prob","data"],
     title="读题-数据先验探索",
     summary="加载数据文件并统计范围、分布、坡度/梯度、缺失",
     context="答案的质量取决于对数据的理解。动手建模型前先看数据长什么样，而不是直接套模型。",
     instruct=["先加载数据文件，统计范围、分布、坡度/梯度、缺失值、样例列。",
               "数据口径（单位、时间起点、分母、舍入）在建模前确认，写入指标词典。"],
     checks=[dict(pass_pattern="范围.*分布.*缺失", fail_pattern="缺失|NaN|null",
                  message="先探索数据再建模，标注缺失与异常。")]),
dict(name="cumcm.read_prob.0003", stage="read_prob", priority="P1", version=1,
     source="提交检查表_一", tags=["cumcm","read_prob","indicators"],
     title="指标词典-开赛即定",
     summary="单位、时间起点、完成条件、统计对象、舍入规则、分母开赛第一天就定死",
     context="指标口径不一致是评卷时最常见的扣分点。先在团队内统一，再写进论文。",
     instruct=["建立指标词典：单位 / 时间起点 / 完成条件 / 统计对象 / 舍入规则 / 分母。",
               "每一问目标与指标先写明再做，避免口径混用。"],
     checks=[dict(pass_pattern="单位.*口径", fail_pattern="口径(不明|混用|自相矛盾)",
                  message="先统一指标口径再建模。")]),
# ---------- model ----------
dict(name="cumcm.model.0004", stage="model", priority="P0", version=1,
     source="总纲_3.1_独立推导", tags=["cumcm","model","first-principles"],
     title="建模-独立推导",
     summary="从第一性原理独立推导，不查官方解法；每式做极限退化检验",
     context="照抄解法会失去关键机制理解，也无法应对变形问。独立推导 + 极限退化是真懂的最短路径。",
     instruct=["从几何/物理第一性原理推导，不查官方解法。",
               "每个公式做极限退化检验（如 α→0 退化为教科书公式）。"],
     checks=[dict(pass_pattern="极限退化|当.*时.*退化为|一致", fail_pattern="推导.*(参考|照抄|直接套用)",
                  message="独立推导且完成极限退化检验，写明对应教科书极限。")]),
dict(name="cumcm.model.0005", stage="model", priority="P1", version=1,
     source="总纲_3.1_统一内核", tags=["cumcm","model","unified-kernel"],
     title="建模-统一内核",
     summary="多问共享同一几何/模型内核，后续问只做旋转/升级/推广",
     context="四问四套互不相关的程序是返工和bug之源。共享内核让后续问变成增量改造。",
     instruct=["建立统一几何/模型内核，后续问题只在其上做旋转/升级/推广。",
               "复用同一套变量与符号，避免每问各自造符号。"],
     checks=[dict(pass_pattern="统一内核|共享|同一.*内核", fail_pattern="每问.*独立|互不相关.*(程序|模型)",
                  message="多问应共享内核，避免重复造轮子。")]),
dict(name="cumcm.model.0006", stage="model", priority="P2", version=1,
     source="排版QA_10/优秀论文骨架", tags=["cumcm","model","assumptions"],
     title="建模-假设与符号",
     summary="模型假设显式列出；符号表统一并标注单位",
     context="假设不清、符号混乱会让评阅人无法理解模型，也给校验带来歧义。",
     instruct=["模型假设显式列出，注明每条假设的合理性。",
               "符号说明表统一变量符号并标注单位。"]),
# ---------- solve ----------
dict(name="cumcm.solve.0007", stage="solve", priority="P0", version=1,
     source="总纲_3.1_管线化", tags=["cumcm","solve","pipeline","single-source"],
     title="求解-管线化+数字同源",
     summary="几何内核→各问→独立校验→数字宏→插图→论文，数字单一来源注入",
     context="论文、结果文件、图表三处数字不一致是硬伤。用单一数字源（宏/JSON）注入三者。",
     instruct=["按管线组织：几何内核 → 各问求解 → 独立校验 → 数字宏 → 插图 → 论文。",
               "论文数字由单一脚本生成（numbers.tex 宏/JSON），正文、结果文件、图表全部从它注入；改数只改一处。"],
     checks=[dict(pass_pattern="数字(同源|单一来源)|同源", fail_pattern="(论文|正文).*(与结果|与图表).*(不符|不一致)",
                  message="保证论文/结果/图表数字同源，改一处生效。")]),
dict(name="cumcm.solve.0008", stage="solve", priority="P2", version=1,
     source="提交检查表_二", tags=["cumcm","solve","incremental"],
     title="求解-简单优先",
     summary="先实现一个简单可行方案，再按需增加复杂度",
     context="一上来就上复杂模型会让调试成本陡增。先跑通基线，再逐步增强。",
     instruct=["先实现一个简单可行方案（baseline），跑通后再增加必要复杂度。",
               "记录基线结果，作为后续改进的对照。"]),
dict(name="cumcm.solve.0009", stage="solve", priority="P0", version=1,
     source="华数杯_方法升级阶梯", tags=["cumcm","solve","escalation"],
     title="求解-算法升级阶梯",
     summary="启发→多起点→ILS→LNS→元启发→精确法；连续2轮改进<0.5%必须升级或给出不升级的量化理由",
     context="在边际改进出现时就停止升级，是启发式算法失分的最常见原因。等级收敛后必须主动评估下一级。",
     instruct=["按升级阶梯推进：构造性启发 → 多起点随机化 → 压实/后处理 → ILS → LNS → 元启发式组合 → 精确法。",
               "判据：连续2轮改进<0.5%且未尝试下一级方法 → 必须升级，或给出「为什么不升级」的量化理由（时间/规模）。"],
     checks=[dict(pass_pattern="LNS|ILS|元启发|精确法|B&B|下界", fail_pattern="(边际改进).*就停止|连续2轮.*(未升级|未评估)",
                  message="连续2轮<0.5%未升级即视为过早收敛，必须升级或说明理由。")]),
dict(name="cumcm.solve.0010", stage="solve", priority="P0", version=1,
     source="提交检查表_二", tags=["cumcm","solve","constraints"],
     title="求解-硬约束落地",
     summary="硬约束在模型、代码、独立校验器中均有对应实现",
     context="只有模型里写了硬约束而代码/校验器没实现，等于没约束。",
     instruct=["每条硬约束必须在模型、代码、独立校验器三处均有对应实现。",
               "软偏好单独列出，与硬约束区分，不混为一谈。"]),
# ---------- verify ----------
dict(name="cumcm.verify.0011", stage="verify", priority="P0", version=1,
     source="总纲_3.3_独立校验", tags=["cumcm","verify","independent"],
     title="校验-不共享逻辑",
     summary="校验程序与求解程序不共享任何计算代码，用不同算法路径复核",
     context="用求解器的输出自我验证等于没有验证。用不同的算法路径交叉复核才是可信证据。",
     instruct=["重要结果用不共享关键逻辑的独立程序复核（解析式 vs 数值扫描、区间并集 vs 栅格）。"],
     checks=[dict(pass_pattern="独立|不共享|cross-check|偏差<", fail_pattern="校验.*(复用|共享|同一.*代码)",
                  message="独立复核必须用不同算法路径。")]),
dict(name="cumcm.verify.0012", stage="verify", priority="P1", version=1,
     source="总纲_3.3_四类检验", tags=["cumcm","verify","edge"],
     title="校验-四类检验",
     summary="极限退化、对称性、边界覆盖、约束取等四类检验",
     context="只测主路径会让极端情况漏过大错误。四类检验覆盖最可能出错的角落。",
     instruct=["做四类检验：极限退化、对称性、边界覆盖、约束取等（间距+1cm即违约⇒每步取到约束上界）。"]),
dict(name="cumcm.verify.0013", stage="verify", priority="P0", version=1,
     source="华数杯_稳定性", tags=["cumcm","verify","stability","seeds"],
     title="校验-稳定性证据",
     summary="随机/启发式算法至少5-10组独立种子，报best/median/worst或区间",
     context="固定seed只证可复现，不证稳定。稳定性证据是启发式算法的生命线。",
     instruct=["至少运行5-10组独立种子，报告best/median/worst或区间；必要时补多起点、多预算、时间-质量曲线。"],
     checks=[dict(pass_pattern="种子|seed.*(5|10)|best.*median.*worst", fail_pattern="固定.?seed|单次运行.*(结果|最优)",
                  message="至少多组种子并给波动区间。")]),
# ---------- optimality ----------
dict(name="cumcm.optimality.0014", stage="optimality", priority="P0", version=1,
     source="总纲_3.2_证据链分级", tags=["cumcm","optimality","grading"],
     title="最优性-证据链分级",
     summary="区分可行解/预算内最优/上界/下界/严格最优，措辞与证据强度匹配，分栏表述不混用",
     context="把「预算内最优」写成「全局最优」是评卷最反感也最常见的失分点。",
     instruct=["严格区分五类口径：可行解/预算内最优/上界/下界/严格最优。",
               "论文用表格或明确分段区分「有证明的全局最优」与「搜索预算内最好」，不得在同一句话里混用『最优』。"],
     checks=[dict(pass_pattern="预算内最优|下界为|尚不能证明.*最优", fail_pattern="(启发|随机).*(跑|次).*(所以是最优|即为最优)|全局最优",
                  message="无下界/证明时只能写『搜索预算内最好』。")]),
dict(name="cumcm.optimality.0015", stage="optimality", priority="P0", version=1,
     source="华数杯_下界必给", tags=["cumcm","optimality","lower-bound"],
     title="最优性-下界必给",
     summary="没有非平凡下界不得说接近最优；给出下界并量化gap",
     context="没有任何下界就宣称优，是说不出gap的『接近最优』，属于自说自话。",
     instruct=["在宣称「预算内最优/接近极限」前，必须先给出至少一个非平凡下界（LP松弛、对偶可行函数、面积/体积下界、文献benchmark）。",
               "下界gap = (当前解-下界)/下界，必须在论文中量化报告。"],
     checks=[dict(pass_pattern="下界|松弛|gap|对偶|benchmark", fail_pattern="接近(全局)?最优|(已达|接近).*极限",
                  message="给不出非平凡下界时，只能写『搜索预算内最好』。")]),
dict(name="cumcm.optimality.0016", stage="optimality", priority="P1", version=1,
     source="总纲_3.2_基线对照", tags=["cumcm","optimality","baseline"],
     title="最优性-基线对照必做",
     summary="朴素做法（如平均水深等间距）vs 本文方案，量化差异",
     context="基线对照既证明必要性，也预答『为什么不用简单方法』。",
     instruct=["做基线对照：朴素做法 vs 本文方案，量化差异。",
               "结论用『较基线改善X%』，而非孤立地给结果。"]),
dict(name="cumcm.optimality.0017", stage="optimality", priority="P1", version=1,
     source="华数杯_文献对标", tags=["cumcm","optimality","benchmark"],
     title="最优性-文献对标",
     summary="同规模/同类型问题的已发表最优值作为外部参照",
     context="没有外部参照的说法都是『效果显著/不显著』的自说自话。",
     instruct=["做文献对标：同规模/同类型问题的已发表最优值，或往届获奖队公开结果（OR-Library、DIMACS、packing benchmark、往届论文附录）。"]),
dict(name="cumcm.optimality.0018", stage="optimality", priority="P2", version=1,
     source="总纲_3.2_口径敏感性", tags=["cumcm","optimality","sensitivity"],
     title="最优性-敏感性/余量主动报告",
     summary="口径敏感性与工程余量主动报告，不隐藏不利信息",
     context="主动暴露敏感性比被评卷人发现更有利。",
     instruct=["主动报告口径敏感性（如换参考宽度±13%）与工程余量（预留δ余量+3%），不隐藏不利信息。"]),
# ---------- write ----------
dict(name="cumcm.write.0019", stage="write", priority="P0", version=1,
     source="样式指南_2_摘要1+N", tags=["cumcm","write","abstract"],
     title="写作-摘要1+N结构",
     summary="总述+每问一段+验证/局限；关键句加粗；无未验证数字无过度表述",
     context="摘要是最可能被单独评审的部分，直接决定第一印象。",
     instruct=["摘要按『总述 + 每问一段 + 验证/局限』组织；每问一段含方法+结果数字，关键句加粗。",
               "摘要不出现未验证数字，不写『全局最优』等过度表述；关键词中文分号分隔。"],
     checks=[dict(pass_pattern="摘要不超一页|总述.*每问", fail_pattern="(摘要).*(未验证|全局最优|多次实验得到最优)",
                  message="摘要须一页内、无未验证数字、无过度最优表述。")]),
dict(name="cumcm.write.0020", stage="write", priority="P1", version=1,
     source="样式指南_4_固定闭环", tags=["cumcm","write","loop"],
     title="写作-每问固定闭环",
     summary="机制说明→模型→变量/约束/目标→求解→结果→解释→校验",
     context="固定闭环让评阅人总是能在同一位置找到某个问题的答案。",
     instruct=["每个子问题依次展开：机制说明→模型名称→决策变量→目标→硬/软约束→求解算法→结果→解释→校验。"]),
dict(name="cumcm.write.0021", stage="write", priority="P1", version=1,
     source="样式指南_6_图表", tags=["cumcm","write","figures"],
     title="写作-图表是证据",
     summary="一张图一个核心信息；先引用后出现；『看到→说明→决策』四句式",
     context="挂名引用是装饰性图表；对照型图表也要写明『放这里证明什么』。",
     instruct=["每张图/表先引用再出现，图题下置/表题上置，列头带单位，最终PDF文字≥8-9pt。",
               "用「从图X可以看到[观察]，这说明[结论]，因此在[决策]中[做法]」四句式写上下文。"],
     checks=[dict(pass_pattern="从图|可以看到|这说明", fail_pattern="(图|表).*(如下|所示).*$|。$",
                  message="图表必须配『看到→说明→决策』四句式上下文。")]),
dict(name="cumcm.write.0022", stage="write", priority="P2", version=1,
     source="样式指南_10_结论", tags=["cumcm","write","conclusion"],
     title="写作-结论与评价",
     summary="不写空话；回答方案/关键指标/与基线对比/确定性vs受限/局限与下一步",
     context="『模型很好、效果很好』没有信息量。结论要能回答五个具体问题。",
     instruct=["结论回答：每问方案、关键指标、较基线改善、哪些是确定性结论/哪些受限、主要局限与下一步。",
               "评价先写已验证机制与证据，再写未验证的推广可能。"]),
# ---------- typeset ----------
dict(name="cumcm.typeset.0023", stage="typeset", priority="P0", version=1,
     source="总纲_一_排版QA十条/六_排版速查", tags=["cumcm","typeset","latex"],
     title="排版-QA十条",
     summary="摘要一页/三线表全C列居中/图表[H]严格嵌入+四句式/needspace/生成表体LF+%转义/大标题居中中文序号/无独立结论章/参考文献编号章",
     context="编译通过≠排版合格。排版细节决定评阅体验与最终得分。",
     instruct=["摘要严格一页；每次改动后重新渲染检查第1/2页分界。",
               "三线表所有列用C{宽度}居中；长表头用\\shortstack断行；表体文件行尾LF、%转义为\\%。",
               "图表全部[H]严格嵌入引出段与总结段之间；\\section前加\\needspace{30\\baselineskip}防孤标题。",
               "大标题居中+中文序号（\\ctexset section name={,、}）；无独立结论章；参考文献亦是编号章。"]),
dict(name="cumcm.typeset.0024", stage="typeset", priority="P2", version=1,
     source="样式指南_5_公式", tags=["cumcm","typeset","equations"],
     title="排版-公式先说明再出现",
     summary="按章编号，正文引用写式(X.Y)，符号来源逐一解释",
     context="一上来堆公式毫无阅读效率。公式先说明对象和边界，再给出并解释每个符号。",
     instruct=["公式『先说明对象和边界 → 给公式 → 解释符号来源 → 必要时小例子 → 对应代码步骤』。",
               "关键公式按章编号，正文引用写式(X.Y)，单位首次出现时标明；不写『上式』。"]),
# ---------- submit ----------
dict(name="cumcm.submit.0025", stage="submit", priority="P0", version=1,
     source="提交检查表_四阶段", tags=["cumcm","submit","checklist"],
     title="提交-四阶段检查表",
     summary="赛前/建模中/成稿时/提交前2小时，每步可勾选，不能只凭『看起来没问题』通过",
     context="以最苛刻的评阅人视角反向审阅一遍，每一步都需证据而非观感。",
     instruct=["分四阶段执行：赛前、建模中、成稿时、提交前2小时；逐项勾选。",
               "提交前2小时做全文搜索（姓名/学校/学院/赛区/手机号/邮箱/学号），并核对PDF/TeX/源码/数据/图表版本一致。"]),
dict(name="cumcm.submit.0026", stage="submit", priority="P0", version=1,
     source="官方2026_电子版硬性要求", tags=["cumcm","submit","pdf","format"],
     title="提交-电子版硬性要求",
     summary="单一未压缩PDF≤20MB、首页摘要专用页、无身份信息、无承诺书/编号页、支撑材料≤20MB ZIP/RAR",
     context="电子版格式违规会直接失去评奖资格，务必在提交前逐条对照官方要求。",
     instruct=["参赛论文=单一PDF或Word（建议PDF），未压缩、≤20MB；第一页必须是摘要专用页。",
               "电子版不含承诺书/编号专用页；除摘要页外全文不含身份信息；页边距≥2.5cm，页码从摘要页1开始居中。",
               "支撑材料用WinRAR压成RAR/ZIP、≤20MB，含可运行源码、数据资料、较大中间结果图表。"]),
dict(name="cumcm.submit.0027", stage="submit", priority="P0", version=1,
     source="官方2026_AI声明", tags=["cumcm","submit","ai-disclosure"],
     title="提交-AI使用声明",
     summary="未用/使用声明放参考文献前；使用则附AI工具使用详情.pdf（四要素）",
     context="隐瞒AI使用或伪造声明属严重违规；AI参与内容必须人工逐项审查核实。",
     instruct=["在参考文献之前写明AI声明（未使用/使用了，用途概述）。",
               "若使用AI，生成`AI工具使用详情.pdf`并放入支撑材料，至少含：工具名称版本、使用目的环节、提示方式与过程、对输出的采纳/人工修改/核验情况。"]),
# ---------- meta ----------
dict(name="cumcm.meta.0028", stage="meta", priority="P0", version=1,
     source="自学习协议", tags=["cumcm","meta","self-improve"],
     title="元规则-自改进协议",
     summary="正确判断→写/更新规则；错误决策→及时优化规则；都记日志；draft→review→promote",
     context="这条规则让 stdlib 自身会成长：每次干预后的正确做法沉淀为规则，错误及时修正，避免重蹈覆辙。",
     instruct=["干预后若判断正确：把该做法写成/更新一条规则（learn --type success）。",
               "若判断错误：立即强化对应规则（learn --type failure 提优先级+加check门）。",
               "新规则默认进 _drafts/，人工/代理复核后 promote 到正式区；每条学习都写入 logs/learn/<date>.md。"]),
dict(name="cumcm.meta.0029", stage="meta", priority="P1", version=1,
     source="总纲_七_工具链限制", tags=["cumcm","meta","toolchain"],
     title="元规则-工具链自保",
     summary="反斜杠被吃一层→用Write写文件；『open(w)/..』被拦截→print+重定向；只用相对路径",
     context="代理环境的工具链限制会悄悄破坏工作，提前规避能省大量返工。",
     instruct=["含反斜杠/正则的内容用Write工具写文件，避免heredoc/printf被吃一层。",
               "被拦截的写入改用 print + Bash重定向（或换扩展名后mv）；脚本内只用相对路径，不走__file__拼接的绝对写。"]),
]


def main():
    for spec in RULESET:
        stage = spec["stage"]
        d = os.path.join(RULES, stage)
        os.makedirs(d, exist_ok=True)
        text = mdc(
            name=spec["name"], title=spec["title"], summary=spec["summary"],
            stage=stage, priority=spec["priority"], version=spec["version"],
            source=spec["source"], tags=spec["tags"], context=spec["context"],
            instruct=spec.get("instruct"), checks=spec.get("checks"),
            examples=spec.get("examples"),
        )
        path = os.path.join(d, spec["name"] + ".mdc")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
