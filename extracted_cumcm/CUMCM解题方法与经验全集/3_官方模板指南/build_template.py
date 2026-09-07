#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Generate CUMCM 2026 paper template DOCX.

Run:
    python build_template.py

This script intentionally creates an editable skeleton only. It does not
contain any problem-specific answer or result.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT = Path(__file__).with_name("Paper_Template_2026.docx")

SIM_SUN = "SimSun"
SIM_HEI = "SimHei"
TIMES = "Times New Roman"
BODY_PT = 12
CAPTION_PT = 10.5
THREE_LINE_SZ = 12


def set_run_fonts(
    run,
    ascii_name: str = TIMES,
    east_name: str = SIM_SUN,
    size: float = BODY_PT,
    bold: bool | None = None,
    italic: bool | None = None,
) -> None:
    run.font.name = ascii_name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), ascii_name)
    rfonts.set(qn("w:hAnsi"), ascii_name)
    rfonts.set(qn("w:eastAsia"), east_name)


def set_style_fonts(style, ascii_name: str, east_name: str) -> None:
    style.font.name = ascii_name
    rpr = style.element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    rfonts.set(qn("w:ascii"), ascii_name)
    rfonts.set(qn("w:hAnsi"), ascii_name)
    rfonts.set(qn("w:eastAsia"), east_name)


def add_para(
    doc: Document,
    text: str,
    style: str = "Normal",
    align: WD_ALIGN_PARAGRAPH = WD_ALIGN_PARAGRAPH.JUSTIFY,
    size: float = BODY_PT,
    ascii_name: str = TIMES,
    east_name: str = SIM_SUN,
    bold: bool = False,
    italic: bool = False,
    first_line: bool = True,
    space_before: float = 0,
    space_after: float = 0,
) -> object:
    paragraph = doc.add_paragraph(style=style)
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.first_line_indent = (
        Pt(24) if first_line and style == "Normal" else Pt(0)
    )
    run = paragraph.add_run(text)
    set_run_fonts(
        run,
        ascii_name=ascii_name,
        east_name=east_name,
        size=size,
        bold=bold,
        italic=italic,
    )
    return paragraph


def add_heading(
    doc: Document,
    text: str,
    level: int,
    size: float,
    space_before: float,
    space_after: float,
) -> object:
    paragraph = doc.add_paragraph(style=f"Heading {level}")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.first_line_indent = Pt(0)
    run = paragraph.add_run(text)
    set_run_fonts(
        run,
        ascii_name=SIM_HEI,
        east_name=SIM_HEI,
        size=size,
        bold=True,
    )
    return paragraph


def add_caption(doc: Document, text: str) -> object:
    paragraph = doc.add_paragraph(style="CUMCM Caption")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Pt(0)
    paragraph.paragraph_format.space_before = Pt(2)
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(text)
    set_run_fonts(
        run,
        ascii_name=TIMES,
        east_name=SIM_SUN,
        size=CAPTION_PT,
        bold=False,
    )
    return paragraph


def _remove_or_append(parent, tag: str, value: str | None = None) -> None:
    existing = parent.find(qn(tag))
    if existing is not None:
        parent.remove(existing)
    if value is None:
        return
    element = OxmlElement(tag)
    element.text = value
    parent.append(element)


def set_tbl_borders(table) -> None:
    """Set a three-line table: top, header underline, bottom, no verticals."""

    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for tag, value, sz in (
        ("w:top", "single", THREE_LINE_SZ),
        ("w:left", "nil", 0),
        ("w:bottom", "single", THREE_LINE_SZ),
        ("w:right", "nil", 0),
        ("w:insideH", "nil", 0),
        ("w:insideV", "nil", 0),
    ):
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), value)
        element.set(qn("w:sz"), str(sz))
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "000000")


def set_header_row_bottom_border(row) -> None:
    for cell in row.cells:
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_borders = tc_pr.find(qn("w:tcBorders"))
        if tc_borders is None:
            tc_borders = OxmlElement("w:tcBorders")
            tc_pr.append(tc_borders)
        bottom = tc_borders.find(qn("w:bottom"))
        if bottom is None:
            bottom = OxmlElement("w:bottom")
            tc_borders.append(bottom)
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "0")
        bottom.set(qn("w:color"), "000000")


def set_table_geometry(table, widths_cm: list[float], indent_dxa: int = 120) -> None:
    table.autofit = False
    table.allow_autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    total_dxa = sum(round(w * 567) for w in widths_cm)

    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.append(tbl_w)
    tbl_w.set(qn("w:w"), str(total_dxa))
    tbl_w.set(qn("w:type"), "dxa")

    tbl_ind = tbl_pr.find(qn("w:tblInd"))
    if tbl_ind is None:
        tbl_ind = OxmlElement("w:tblInd")
        tbl_pr.append(tbl_ind)
    tbl_ind.set(qn("w:w"), str(indent_dxa))
    tbl_ind.set(qn("w:type"), "dxa")

    layout = tbl_pr.find(qn("w:tblLayout"))
    if layout is None:
        layout = OxmlElement("w:tblLayout")
        tbl_pr.append(layout)
    layout.set(qn("w:type"), "fixed")

    grid = table._tbl.find(qn("w:tblGrid"))
    if grid is not None:
        for col_elem in list(grid):
            grid.remove(col_elem)
        for width_cm in widths_cm:
            col = OxmlElement("w:gridCol")
            col.set(qn("w:w"), str(round(width_cm * 567)))
            grid.append(col)

    for row in table.rows:
        for idx, width_cm in enumerate(widths_cm):
            cell = row.cells[idx]
            cell.width = Cm(width_cm)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_before = Pt(1)
                paragraph.paragraph_format.space_after = Pt(1)
                paragraph.paragraph_format.first_line_indent = Pt(0)
                for run in paragraph.runs:
                    set_run_fonts(
                        run,
                        ascii_name=TIMES,
                        east_name=SIM_SUN,
                        size=10.5,
                    )


def add_table(
    doc: Document,
    header: list[str],
    rows: list[list[str]],
    widths_cm: list[float],
    caption: str | None = None,
) -> object:
    if caption:
        add_caption(doc, caption)
    table = doc.add_table(rows=1 + len(rows), cols=len(header))
    table.style = "Table Grid"
    for idx, text in enumerate(header):
        table.rows[0].cells[idx].text = text
    for row_idx, row in enumerate(rows, start=1):
        for col_idx, text in enumerate(row):
            table.rows[row_idx].cells[col_idx].text = text
    set_table_geometry(table, widths_cm)
    set_tbl_borders(table)
    set_header_row_bottom_border(table.rows[0])
    for cell in table.rows[0].cells:
        for paragraph in cell.paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
    return table


def add_footer_page_number(doc: Document) -> None:
    section = doc.sections[0]
    footer = section.footer
    paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run()
    set_run_fonts(run, ascii_name=TIMES, east_name=SIM_SUN, size=10.5)

    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_char_separate = OxmlElement("w:fldChar")
    fld_char_separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._element.extend([fld_char_begin, instr, fld_char_separate, text, fld_char_end])


def configure_document() -> Document:
    doc = Document()
    section = doc.sections[0]
    section.start_type = WD_SECTION_START.NEW_PAGE
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.header_distance = Cm(1.5)
    section.footer_distance = Cm(1.5)
    section.different_first_page_header_footer = False

    normal = doc.styles["Normal"]
    set_style_fonts(normal, TIMES, SIM_SUN)
    normal.font.size = Pt(BODY_PT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.first_line_indent = Pt(24)

    heading_specs = [
        (1, 14, 18, 10),
        (2, 13, 12, 6),
        (3, 12, 9, 4),
    ]
    for level, size, before, after in heading_specs:
        style = doc.styles[f"Heading {level}"]
        set_style_fonts(style, SIM_HEI, SIM_HEI)
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.first_line_indent = Pt(0)

    caption_style = doc.styles.add_style("CUMCM Caption", 1)
    set_style_fonts(caption_style, TIMES, SIM_SUN)
    caption_style.font.size = Pt(CAPTION_PT)
    caption_style.paragraph_format.space_before = Pt(2)
    caption_style.paragraph_format.space_after = Pt(2)
    caption_style.paragraph_format.first_line_indent = Pt(0)

    add_footer_page_number(doc)
    return doc


def build() -> None:
    doc = configure_document()

    add_para(
        doc,
        "2026 年全国大学生数学建模竞赛",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=16,
        ascii_name=SIM_HEI,
        east_name=SIM_HEI,
        bold=True,
        first_line=False,
        space_after=10,
    )
    add_para(
        doc,
        "【请填写题目名称】",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=16,
        ascii_name=SIM_HEI,
        east_name=SIM_HEI,
        bold=True,
        first_line=False,
        space_after=10,
    )
    add_para(
        doc,
        "摘　　要",
        align=WD_ALIGN_PARAGRAPH.CENTER,
        size=16,
        ascii_name=SIM_HEI,
        east_name=SIM_HEI,
        bold=True,
        first_line=False,
        space_after=12,
    )
    add_para(
        doc,
        "【总述段：说明问题本质、总体建模思路、核心方法。不要只写“我们建立了优化模型”。】",
    )
    add_para(
        doc,
        "【问题一段：问题目标、模型名称、关键机制、求解方法、核心结果。】",
    )
    add_para(
        doc,
        "【问题二段：问题目标、模型名称、关键机制、求解方法、核心结果。】",
    )
    add_para(
        doc,
        "【问题三段：问题目标、模型名称、关键机制、求解方法、核心结果。】",
    )
    add_para(
        doc,
        "【验证段：独立校验、稳定性、最优性边界、主要局限。】",
    )
    add_para(
        doc,
        "关键词：【关键词一】；【关键词二】；【关键词三】；【关键词四】",
        bold=False,
        first_line=False,
        space_after=12,
    )

    doc.add_page_break()

    add_heading(doc, "1 问题重述", 1, 14, 18, 10)
    add_para(doc, "【用你自己的话概括问题背景、研究对象、决策对象、已知数据、各问任务和输出要求。不要大段照抄题目。】")

    add_heading(doc, "2 问题分析", 1, 14, 18, 10)
    add_para(doc, "【先说明真正困难在哪里，为什么常规模型不够；再说明各问如何共享同一套状态、约束和编码，最后说明整体建模与求解路线。】")

    add_heading(doc, "3 模型假设", 1, 14, 18, 10)
    add_para(doc, "1. 【假设一：说明对象、时间、数据口径和边界。】", first_line=False)
    add_para(doc, "2. 【假设二：说明简化是否影响结果的实际意义。】", first_line=False)
    add_para(doc, "3. 【假设三：说明哪些假设会被敏感性分析或独立验证覆盖。】", first_line=False)

    add_heading(doc, "4 符号说明", 1, 14, 18, 10)
    add_table(
        doc,
        ["符号", "含义", "符号", "含义"],
        [
            ["x", "【变量：说明】", "y", "【变量：说明】"],
            ["f(x)", "【目标：说明】", "C", "【约束集合：说明】"],
            ["A", "【参数：说明】", "B", "【参数：说明】"],
        ],
        [2.2, 5.3, 2.2, 5.3],
        "表1 主要符号及其含义",
    )

    add_heading(doc, "5 模型建立与求解", 1, 14, 18, 10)
    add_heading(doc, "5.1 问题一：模型的建立与求解", 2, 13, 12, 6)
    add_heading(doc, "5.1.1 问题分析与建模机制", 3, 12, 9, 4)
    add_para(doc, "【1 至 3 段自然语言：问题难点、如何取舍、为什么选择该机制。】")
    add_heading(doc, "5.1.2 决策变量、约束与目标", 3, 12, 9, 4)
    add_para(doc, "决策变量为【变量】；约束为【硬约束】；目标函数为【目标】。")
    add_para(doc, "min f(x)   s.t.  x ∈ C", align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, space_before=6, space_after=6)
    add_caption(doc, "式(1) 问题一数学模型")
    add_para(doc, "【解释公式中每一项，并结合一个小例子说明如何判断可行。】")
    add_heading(doc, "5.1.3 求解算法与结果", 3, 12, 9, 4)
    add_para(doc, "【说明算法选择原因、可行解构造、搜索预算、停止准则、种子与实现细节。】")
    add_para(doc, "【算法求得当前预算内最优可行解为【数值】；独立校验确认【约束通过情况】。】")
    add_table(
        doc,
        ["指标", "当前结果", "与基线比较", "校验状态"],
        [
            ["【指标一】", "【数值+单位】", "【百分比】", "【PASS/待核验】"],
            ["【指标二】", "【数值+单位】", "【百分比】", "【PASS/待核验】"],
        ],
        [3.0, 3.0, 3.0, 4.0],
        "表2 问题一关键结果",
    )

    add_heading(doc, "5.2 问题二：模型的建立与求解", 2, 13, 12, 6)
    add_para(doc, "【同上：机制说明 → 模型名称 → 变量/约束/目标 → 求解 → 结果与解释。】")
    add_heading(doc, "5.3 问题三：模型的建立与求解", 2, 13, 12, 6)
    add_para(doc, "【同上。】")
    add_heading(doc, "5.4 问题四：模型的建立与求解", 2, 13, 12, 6)
    add_para(doc, "【同上。若某问使用完整枚举或严格证明，明确标注“严格最优”。】")

    add_heading(doc, "6 模型验证与结果分析", 1, 14, 18, 10)
    add_heading(doc, "6.1 独立复算", 2, 13, 12, 6)
    add_para(doc, "【用不共享关键逻辑的校验程序重新计算每个结果，并列出约束通过、目标一致、边界一致等证据。】")
    add_heading(doc, "6.2 与基线或参考方案的比较", 2, 13, 12, 6)
    add_para(doc, "【定义 Gap、比较对象、单位与口径；给出绝对变化和相对变化，并解释来源。】")
    add_para(doc, "【此处插入图1：结果对比示意图】", align=WD_ALIGN_PARAGRAPH.CENTER, first_line=False, space_before=8, space_after=8)
    add_caption(doc, "图1 结果对比示意图（提交前替换为矢量图）")
    add_para(doc, "【从图1可以看到【具体观察】；这说明【机制/结论】；因此【决策建议】。】")
    add_heading(doc, "6.3 敏感性、稳定性与收敛性分析", 2, 13, 12, 6)
    add_table(
        doc,
        ["种子", "最好值", "中位数", "最差值", "运行时间", "是否达标"],
        [
            ["【1】", "【值】", "【值】", "【值】", "【时间】", "【是/否】"],
            ["【2】", "【值】", "【值】", "【值】", "【时间】", "【是/否】"],
            ["【3】", "【值】", "【值】", "【值】", "【时间】", "【是/否】"],
            ["【4】", "【值】", "【值】", "【值】", "【时间】", "【是/否】"],
            ["【5】", "【值】", "【值】", "【值】", "【时间】", "【是/否】"],
        ],
        [1.6, 2.8, 2.8, 2.8, 2.8, 2.8],
        "表3 随机算法的多组种子实验",
    )
    add_para(doc, "【分析结论：当前预算下表现是否稳定、波动来源、是否达到目标；不要写成“算法全局稳定”。】")

    add_heading(doc, "7 模型评价与改进", 1, 14, 18, 10)
    add_heading(doc, "7.1 模型优点", 2, 13, 12, 6)
    add_para(doc, "【只写已验证的优点，并说明它解决了什么具体问题。】")
    add_heading(doc, "7.2 局限与改进方向", 2, 13, 12, 6)
    add_para(doc, "【列出假设限制、计算复杂度、数据覆盖、验证边界；下一步可以做什么，为什么有意义。】")

    add_heading(doc, "8 结论", 1, 14, 18, 10)
    add_para(doc, "【每个问题总结“方案 + 指标 + 证据强度”，再给出整体结论和主要风险。】")

    add_heading(doc, "AI 工具使用声明", 1, 14, 18, 10)
    add_para(doc, "【二选一，删除另一句】", first_line=False)
    add_para(doc, "未使用：", first_line=False)
    add_para(doc, "本参赛队在竞赛过程中未使用任何 AI 工具。", first_line=False)
    add_para(doc, "使用：", first_line=False)
    add_para(doc, "本参赛队在竞赛过程中使用了 AI 工具，主要用于【简要用途，如语言润色、代码调试等】，详细使用情况见支撑材料。", first_line=False)

    doc.add_page_break()
    add_heading(doc, "参考文献", 1, 14, 18, 10)
    add_para(doc, "【作者】. 【文献标题】[J]. 【期刊名】, 【年份】, 【卷(期)】: 【页码】.", first_line=False)
    add_para(doc, "【作者】. 【文献标题】[C]//【会议论文集名】. 【出版地】: 【出版社】, 【年份】: 【页码】.", first_line=False)
    add_para(doc, "【作者】. 【文献标题】[M]. 【版本】. 【出版地】: 【出版社】, 【年份】.", first_line=False)

    add_heading(doc, "附录A 支撑材料文件列表", 1, 14, 18, 10)
    add_table(
        doc,
        ["目录/文件", "内容", "对应论文位置"],
        [
            ["code/", "【完整可运行源码】", "【正文章节】"],
            ["data/", "【自主收集数据】", "【正文章节】"],
            ["results/", "【结构化结果】", "【正文章节】"],
            ["figures/", "【图表源文件】", "【正文章节】"],
            ["AI工具使用详情.pdf", "【AI使用详情，若使用】", "【AI声明】"],
        ],
        [4.5, 5.5, 5.0],
        "表4 支撑材料文件列表与用途",
    )
    add_para(doc, "【如果确实没有用到程序，请在本附录中写：本论文没有用到程序。】")

    add_heading(doc, "附录B 完整可运行源程序", 1, 14, 18, 10)
    add_para(doc, "%% TODO: 粘贴完整、可运行的源程序。提交前必须在干净环境执行一次，并确认输出与论文一致。", first_line=False)
    add_para(doc, "print(\"replace this with your complete source code\")", first_line=False)

    add_heading(doc, "附录C 数据与复现说明", 1, 14, 18, 10)
    add_para(doc, "【写明依赖环境、版本、输入文件、运行命令、输出文件、随机种子、运行时间和结果一致性检查。】")

    add_heading(doc, "附录D 大型中间结果图表", 1, 14, 18, 10)
    add_para(doc, "【此处放代码生成的高分辨率或矢量图；正文只保留最重要的结果图。】")

    add_heading(doc, "附录E AI 工具使用详情", 1, 14, 18, 10)
    add_para(doc, "【如使用AI，在此或配套PDF中记录工具名称/版本、使用环节、主要提示、采纳与人工核验情况。】")

    doc.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
