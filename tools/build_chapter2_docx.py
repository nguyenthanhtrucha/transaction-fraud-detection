from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_ALIGN_VERTICAL, WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt, RGBColor


FONT = "Times New Roman"
BODY_SIZE = Pt(13)


def set_run_font(run, size=BODY_SIZE, *, bold=None, italic=None):
    run.font.name = FONT
    run.font.size = size
    run.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.get_or_add_rFonts()
    for attr in ("ascii", "hAnsi", "eastAsia", "cs"):
        rfonts.set(qn(f"w:{attr}"), FONT)


def format_paragraph(paragraph, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line=1.5,
                     before=0, after=6, keep_with_next=False):
    paragraph.alignment = align
    pf = paragraph.paragraph_format
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.widow_control = True
    pf.keep_with_next = keep_with_next


INLINE_TOKEN = re.compile(r"(\*\*.*?\*\*|`.*?`|\\\(.*?\\\))")


def add_math_run(paragraph, value: str):
    value = value.strip()
    match = re.fullmatch(r"([A-Za-z])_([A-Za-z0-9]+)", value)
    if match:
        base = paragraph.add_run(match.group(1))
        set_run_font(base, italic=True)
        sub = paragraph.add_run(match.group(2))
        set_run_font(sub, italic=True)
        sub.font.subscript = True
        return
    run = paragraph.add_run(value)
    set_run_font(run, italic=True)


def add_inline(paragraph, text: str, *, base_bold=False):
    pos = 0
    for match in INLINE_TOKEN.finditer(text):
        if match.start() > pos:
            run = paragraph.add_run(text[pos:match.start()])
            set_run_font(run, bold=base_bold)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_run_font(run, bold=True)
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_run_font(run, italic=True)
        else:
            add_math_run(paragraph, token[2:-2])
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        set_run_font(run, bold=base_bold)


def set_cell_margins(cell, top=70, start=90, bottom=70, end=90):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{name}"))
        if node is None:
            node = OxmlElement(f"w:{name}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


def set_cell_fill(cell, color):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), color)


def set_table_borders(table, color="D9D9D9", size="8"):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), size)
        node.set(qn("w:color"), color)


def remove_table_borders(table):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        node = borders.find(qn(f"w:{edge}"))
        if node is None:
            node = OxmlElement(f"w:{edge}")
            borders.append(node)
        node.set(qn("w:val"), "nil")


def repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    tr_pr.append(marker)


def prevent_row_split(row):
    tr_pr = row._tr.get_or_add_trPr()
    marker = OxmlElement("w:cantSplit")
    tr_pr.append(marker)


def add_table(doc, rows):
    cols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths_by_cols = {
        3: [Mm(27), Mm(48), Mm(85)],
        4: [Mm(36), Mm(28), Mm(42), Mm(54)],
    }
    widths = widths_by_cols.get(cols, [Mm(160 / cols)] * cols)
    set_table_borders(table)
    repeat_table_header(table.rows[0])
    for r_index, source_row in enumerate(rows):
        row = table.rows[r_index]
        if r_index == 0:
            prevent_row_split(row)
        for c_index, value in enumerate(source_row):
            cell = row.cells[c_index]
            cell.width = widths[c_index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)
            if r_index == 0:
                set_cell_fill(cell, "D9E2F3")
            elif r_index % 2 == 0:
                set_cell_fill(cell, "F7F9FC")
            paragraph = cell.paragraphs[0]
            format_paragraph(
                paragraph,
                align=WD_ALIGN_PARAGRAPH.CENTER if r_index == 0 or c_index == 0 else WD_ALIGN_PARAGRAPH.LEFT,
                line=1.15,
                after=0,
                keep_with_next=False,
            )
            add_inline(paragraph, value, base_bold=(r_index == 0))
    spacer = doc.add_paragraph()
    format_paragraph(spacer, line=1.0, after=0)
    spacer.paragraph_format.space_after = Pt(2)


def add_equation(doc, image_path: Path, number: str, width_cm: float):
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    remove_table_borders(table)
    table.columns[0].width = Mm(145)
    table.columns[1].width = Mm(15)
    left, right = table.rows[0].cells
    left.width = Mm(145)
    right.width = Mm(15)
    for cell in (left, right):
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_margins(cell, 0, 0, 0, 0)
    p_left = left.paragraphs[0]
    format_paragraph(p_left, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.0, after=0)
    p_left.add_run().add_picture(str(image_path), width=Cm(width_cm))
    p_right = right.paragraphs[0]
    format_paragraph(p_right, align=WD_ALIGN_PARAGRAPH.RIGHT, line=1.0, after=0)
    run = p_right.add_run(number)
    set_run_font(run)
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
    spacer = doc.add_paragraph()
    format_paragraph(spacer, line=1.0, after=3)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    for node in (begin, instr, separate, text, end):
        run._r.append(node)
    set_run_font(run)


def configure_document(doc):
    section = doc.sections[0]
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(30)
    section.right_margin = Mm(20)
    section.top_margin = Mm(20)
    section.bottom_margin = Mm(20)
    section.header_distance = Mm(12.5)
    section.footer_distance = Mm(12.5)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = BODY_SIZE
    normal._element.rPr.rFonts.set(qn("w:ascii"), FONT)
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        style = doc.styles[name]
        style.font.name = FONT
        style.font.size = BODY_SIZE
        style.font.bold = True
        style.font.color.rgb = RGBColor(0, 0, 0)
        style._element.rPr.rFonts.set(qn("w:ascii"), FONT)
        style._element.rPr.rFonts.set(qn("w:hAnsi"), FONT)
        style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        style.paragraph_format.line_spacing = 1.5
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.keep_together = True
    doc.styles["Title"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["Title"].paragraph_format.space_after = Pt(12)
    doc.styles["Heading 1"].paragraph_format.space_before = Pt(12)
    doc.styles["Heading 1"].paragraph_format.space_after = Pt(6)
    doc.styles["Heading 2"].paragraph_format.space_before = Pt(10)
    doc.styles["Heading 2"].paragraph_format.space_after = Pt(3)
    doc.styles["Heading 3"].paragraph_format.space_before = Pt(8)
    doc.styles["Heading 3"].paragraph_format.space_after = Pt(3)

    add_page_number(section.footer.paragraphs[0])
    doc.core_properties.title = "Chương 2 Cơ sở lý thuyết"
    doc.core_properties.subject = "Cơ sở lý thuyết và nền tảng công nghệ của hệ thống VIGIL"


def parse_table(lines, start):
    rows = []
    index = start
    while index < len(lines) and lines[index].strip().startswith("|"):
        cells = [cell.strip() for cell in lines[index].strip().strip("|").split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
            rows.append(cells)
        index += 1
    return rows, index


def build(source_path: Path, output_path: Path, equation_dir: Path):
    lines = source_path.read_text(encoding="utf-8-sig").splitlines()
    doc = Document()
    configure_document(doc)

    index = 0
    equation_index = 0
    while index < len(lines):
        raw = lines[index].rstrip()
        stripped = raw.strip()
        if not stripped:
            index += 1
            continue

        if stripped.startswith("# "):
            paragraph = doc.add_paragraph(style="Title")
            format_paragraph(paragraph, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.5, after=12, keep_with_next=True)
            add_inline(paragraph, stripped[2:].strip().upper(), base_bold=True)
            index += 1
            continue
        if stripped.startswith("## "):
            paragraph = doc.add_paragraph(style="Heading 1")
            add_inline(paragraph, stripped[3:].strip(), base_bold=True)
            index += 1
            continue
        if stripped.startswith("### "):
            paragraph = doc.add_paragraph(style="Heading 2")
            add_inline(paragraph, stripped[4:].strip(), base_bold=True)
            index += 1
            continue

        if stripped.startswith("**Bảng") and stripped.endswith("**"):
            paragraph = doc.add_paragraph()
            format_paragraph(paragraph, align=WD_ALIGN_PARAGRAPH.CENTER, line=1.5, before=6, after=3, keep_with_next=True)
            add_inline(paragraph, stripped[2:-2], base_bold=True)
            index += 1
            continue

        if stripped.startswith("|"):
            rows, index = parse_table(lines, index)
            add_table(doc, rows)
            continue

        if stripped == r"\[":
            equation_index += 1
            index += 1
            while index < len(lines) and lines[index].strip() != r"\]":
                index += 1
            index += 1
            image = equation_dir / f"equation_2_{equation_index}.png"
            add_equation(doc, image, f"(2.{equation_index})", 5.2 if equation_index == 1 else 10.8)
            continue

        if stripped.startswith("- "):
            while index < len(lines) and lines[index].strip().startswith("- "):
                value = lines[index].strip()[2:].strip()
                paragraph = doc.add_paragraph()
                format_paragraph(paragraph, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line=1.5, after=3)
                paragraph.paragraph_format.left_indent = Cm(0.75)
                paragraph.paragraph_format.first_line_indent = Cm(-0.5)
                bullet = paragraph.add_run("•  ")
                set_run_font(bullet)
                add_inline(paragraph, value)
                index += 1
                while index < len(lines) and lines[index].strip() and not lines[index].strip().startswith(("- ", "#", "|", r"\[")):
                    continuation = lines[index].strip()
                    run = paragraph.add_run(" " + continuation)
                    set_run_font(run)
                    index += 1
            continue

        paragraph_lines = [stripped]
        index += 1
        while index < len(lines):
            candidate = lines[index].strip()
            if not candidate or candidate.startswith(("#", "|", "- ", r"\[")) or (candidate.startswith("**Bảng") and candidate.endswith("**")):
                break
            paragraph_lines.append(candidate)
            index += 1
        paragraph = doc.add_paragraph()
        format_paragraph(paragraph, align=WD_ALIGN_PARAGRAPH.JUSTIFY, line=1.5, after=6)
        add_inline(paragraph, " ".join(paragraph_lines))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(output_path)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit("Usage: build_chapter2_docx.py source.txt output.docx equation_dir")
    build(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
