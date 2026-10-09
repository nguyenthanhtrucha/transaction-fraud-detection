from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"


def para_text(p_el):
    return "".join(t.text or "" for t in p_el.iter(qn("w:t"))).strip()


def remove_paragraph(paragraph):
    parent = paragraph._element.getparent()
    parent.remove(paragraph._element)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement("w:tblHeader")
    tbl_header.set(qn("w:val"), "true")
    tr_pr.append(tbl_header)


def replace_style_from_template(doc, template, style_id):
    dst = doc.styles.element
    src_nodes = template.styles.element.xpath(f"w:style[@w:styleId='{style_id}']")
    dst_nodes = dst.xpath(f"w:style[@w:styleId='{style_id}']")
    if not src_nodes:
        return
    new_node = copy.deepcopy(src_nodes[0])
    if dst_nodes:
        idx = dst.index(dst_nodes[0])
        dst.remove(dst_nodes[0])
        dst.insert(idx, new_node)
    else:
        dst.append(new_node)


def ensure_caption_style(doc, name):
    try:
        style = doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Caption"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    style.font.italic = True
    pf = style.paragraph_format
    pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf.line_spacing = 1.0
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    return style


def ensure_appendix_heading_style(doc):
    name = "Appendix Heading"
    try:
        style = doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    style.base_style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    style.font.bold = True
    pf = style.paragraph_format
    pf.space_before = Pt(10)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    pf.left_indent = Cm(0)
    return style


def add_abbreviation_table(doc, heading_para):
    rows = [
        ("AML", "Anti-Money Laundering", "Chống rửa tiền"),
        ("ATO", "Account Takeover", "Chiếm đoạt tài khoản"),
        ("API", "Application Programming Interface", "Giao diện lập trình ứng dụng"),
        ("FRD", "Fraud Detection", "Phát hiện gian lận"),
        ("KYC", "Know Your Customer", "Nhận biết khách hàng"),
        ("PEP", "Politically Exposed Person", "Người có ảnh hưởng chính trị"),
        ("RBAC", "Role-Based Access Control", "Kiểm soát truy cập theo vai trò"),
        ("SAR", "Suspicious Activity Report", "Báo cáo hoạt động đáng ngờ"),
        ("STR", "Suspicious Transaction Report", "Báo cáo giao dịch đáng ngờ"),
        ("TM", "Transaction Monitoring", "Giám sát giao dịch"),
        ("UUID", "Universally Unique Identifier", "Mã định danh duy nhất"),
        ("DLQ", "Dead-Letter Queue", "Hàng đợi thư chết"),
    ]
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = [Cm(2.2), Cm(5.7), Cm(7.9)]
    headers = ["Từ viết tắt", "Tên tiếng Anh", "Ý nghĩa tiếng Việt"]
    for i, cell in enumerate(table.rows[0].cells):
        cell.width = widths[i]
        cell.text = headers[i]
        set_cell_shading(cell, "B7DEE8")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.0
            p.paragraph_format.space_after = Pt(0)
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(11)
    set_repeat_table_header(table.rows[0])
    for ridx, values in enumerate(rows, start=1):
        cells = table.add_row().cells
        for i, value in enumerate(values):
            cells[i].width = widths[i]
            cells[i].text = value
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if ridx % 2 == 0:
                set_cell_shading(cells[i], "EAF4F7")
            for p in cells[i].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if i == 0 else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(0)
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(11)
    heading_para._p.addnext(table._tbl)


def insert_caption_before_table(doc, table, text, style):
    p = doc.add_paragraph(text, style=style)
    table._tbl.addprevious(p._p)


def normalize_table_captions(doc, table_style):
    # Existing captions in the content source were plain Normal paragraphs.
    for p in doc.paragraphs:
        if re.match(r"^Bảng\s+\d+\.\d+\.", p.text.strip(), re.IGNORECASE):
            p.style = table_style

    captions = {
        4: "Bảng 3.1. Nhóm tác nhân và ca sử dụng",
        5: "Bảng 3.2. Danh mục quy tắc hiện hành",
        6: "Bảng 4.1. Kết quả kiểm thử tái lập",
        7: "Bảng 5.1. Đối chiếu mục tiêu và kết quả",
        8: "Bảng 5.2. Hạn chế, tác động nghiệp vụ và khuyến nghị",
        9: "Bảng PL.1. Ma trận truy vết yêu cầu",
    }
    existing = {p.text.strip() for p in doc.paragraphs}
    for table_index, caption in captions.items():
        if table_index < len(doc.tables) and caption not in existing:
            insert_caption_before_table(doc, doc.tables[table_index], caption, table_style)


def set_front_heading(paragraph, page_break=True):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.page_break_before = page_break
    paragraph.paragraph_format.space_after = Pt(12)
    for run in paragraph.runs:
        run.bold = True
        run.font.name = "Times New Roman"
        run.font.size = Pt(14)


def make_marker_paragraph(text):
    p = OxmlElement("w:p")
    ppr = OxmlElement("w:pPr")
    pstyle = OxmlElement("w:pStyle")
    pstyle.set(qn("w:val"), "Normal")
    ppr.append(pstyle)
    p.append(ppr)
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = text
    r.append(t)
    p.append(r)
    return p


def replace_region_with_marker(doc, start_text, end_text, marker, preserve_section_break=False):
    body = doc.element.body
    children = list(body.iterchildren())
    start = find_body_paragraph(body, start_text)
    end = find_body_paragraph(body, end_text)
    i0 = children.index(start)
    i1 = children.index(end)
    for child in children[i0 + 1:i1]:
        if preserve_section_break and child.tag == qn("w:p") and child.find("w:pPr/w:sectPr", {"w": W_NS}) is not None:
            continue
        body.remove(child)
    start.addnext(make_marker_paragraph(marker))


def normalize_doc(doc, template):
    # Bring the reference's core role styles into the content-bearing copy.
    for sid in ["Normal", "Title", "Heading1", "Heading2", "Heading3", "Caption", "TOC1", "TOC2", "TOC3", "TableofFigures"]:
        replace_style_from_template(doc, template, sid)

    figure_style = ensure_caption_style(doc, "Figure Caption")
    table_style = ensure_caption_style(doc, "Table Caption")
    appendix_heading_style = ensure_appendix_heading_style(doc)

    # Remove an accidental full-stop paragraph and one duplicated theory paragraph.
    for p in list(doc.paragraphs):
        if p.text.strip() == ".":
            remove_paragraph(p)
    seen = None
    for p in list(doc.paragraphs):
        text = p.text.strip()
        if text and text == seen and text.startswith("Mẫu hình hành vi, hay typology"):
            remove_paragraph(p)
            continue
        seen = text

    # Correct a heading typo and normalize imported web paragraphs.
    for p in doc.paragraphs:
        if p.text.strip() == "Mục tiêu đề bài":
            for r in p.runs:
                r.text = ""
            p.add_run("Mục tiêu đề tài")
        if p.style and p.style.name == "Normal (Web)":
            p.style = doc.styles["Normal"]

    # Apply role-specific caption styles while preserving caption text.
    for p in doc.paragraphs:
        text = p.text.strip()
        if not p.style or p.style.name not in {"Caption", "Figure Caption", "Table Caption"}:
            continue
        if re.match(r"^Hình(?:\s+PL\.)?\s*\d", text, re.IGNORECASE):
            p.style = figure_style
        elif re.match(r"^Bảng\s+\d", text, re.IGNORECASE):
            p.style = table_style

    in_appendix_images = False
    for p in doc.paragraphs:
        text = p.text.strip()
        if text == "PHỤ LỤC. DANH MỤC GIAO DIỆN ĐÃ CHỤP":
            in_appendix_images = True
            continue
        if in_appendix_images and text in {"Giao diện công khai", "Analyst", "Compliance Officer", "Administrator"}:
            p.style = appendix_heading_style

    # Rebuild the abbreviation section as the table pattern used by the reference.
    abbr_heading = next(p for p in doc.paragraphs if p.text.strip() == "DANH MỤC TỪ VIẾT TẮT")
    for p in list(doc.paragraphs):
        if p.text.strip().startswith("AML —"):
            remove_paragraph(p)
    add_abbreviation_table(doc, abbr_heading)
    normalize_table_captions(doc, table_style)

    # Replace stale cached lists with stable markers for Word to rebuild later.
    replace_region_with_marker(doc, "MỤC LỤC", "DANH MỤC TỪ VIẾT TẮT", "[[TOC_MAIN]]")
    replace_region_with_marker(doc, "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG", "[[TOC_FIGURES]]")
    replace_region_with_marker(doc, "DANH MỤC BẢNG", "TỔNG QUAN ĐỀ TÀI", "[[TOC_TABLES]]", True)

    front_titles = {
        "LỜI CẢM ƠN", "NHẬN XÉT CỦA GIÁO VIÊN HƯỚNG DẪN",
        "TÓM TẮT ĐỒ ÁN NGÀNH", "ABSTRACT", "MỤC LỤC",
        "DANH MỤC TỪ VIẾT TẮT", "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG",
    }
    for p in doc.paragraphs:
        if p.text.strip() in front_titles:
            set_front_heading(p, True)

    for p in doc.paragraphs:
        if p.text.strip() in {
            "TÀI LIỆU THAM KHẢO",
            "PHỤ LỤC. MA TRẬN TRUY VẾT YÊU CẦU",
            "PHỤ LỤC. DANH MỤC GIAO DIỆN ĐÃ CHỤP",
        }:
            set_front_heading(p, True)

    # Sustained prose follows the supplied 13 pt / 1.5-line academic format.
    in_main = False
    for p in doc.paragraphs:
        text = p.text.strip()
        if text == "TỔNG QUAN ĐỀ TÀI":
            in_main = True
        if not in_main or not p.style:
            continue
        if p.style.name == "Normal" and text and not p._p.xpath(".//w:drawing|.//w:pict"):
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.line_spacing = 1.5
            p.paragraph_format.space_after = Pt(6)
            for r in p.runs:
                r.font.name = "Times New Roman"
                r.font.size = Pt(13)

    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.0)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)


def find_body_paragraph(body, exact_text):
    for child in body.iterchildren():
        if child.tag == qn("w:p") and para_text(child) == exact_text:
            return child
    raise ValueError(f"Paragraph not found: {exact_text}")


def previous_para(body, element):
    children = list(body.iterchildren())
    idx = children.index(element)
    for i in range(idx - 1, -1, -1):
        if children[i].tag == qn("w:p"):
            return children[i]
    raise ValueError("No previous paragraph")


def get_or_add_ppr(p):
    ppr = p.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p.insert(0, ppr)
    return ppr


def remove_child(parent, tag):
    for node in list(parent.findall(qn(tag))):
        parent.remove(node)


def set_pg_num_type(sect, fmt=None, start=None):
    remove_child(sect, "w:pgNumType")
    if fmt is None and start is None:
        return
    node = OxmlElement("w:pgNumType")
    if fmt:
        node.set(qn("w:fmt"), fmt)
    if start is not None:
        node.set(qn("w:start"), str(start))
    # place before columns/docGrid when possible
    sect.append(node)


def repair_sections(doc):
    body = doc.element.body
    thanks = find_body_paragraph(body, "LỜI CẢM ƠN")
    summary = find_body_paragraph(body, "TÓM TẮT ĐỒ ÁN NGÀNH")
    abstract = find_body_paragraph(body, "ABSTRACT")
    chapter1 = find_body_paragraph(body, "TỔNG QUAN ĐỀ TÀI")

    # Remove the two unnecessary internal section breaks that restart Roman numbering.
    for title in [summary, abstract]:
        prev = previous_para(body, title)
        ppr = prev.find(qn("w:pPr"))
        if ppr is not None:
            remove_child(ppr, "w:sectPr")

    # Existing front-matter break before Chapter 1 controls the Roman-numbered section.
    front_end = previous_para(body, chapter1)
    front_ppr = get_or_add_ppr(front_end)
    front_sect = front_ppr.find(qn("w:sectPr"))
    if front_sect is None:
        raise ValueError("Front-matter section break is missing")
    set_pg_num_type(front_sect, "lowerRoman", 1)

    footer_rids = [rid for rid, rel in doc.part.rels.items() if rel.reltype.endswith("/footer")]
    if not footer_rids:
        raise ValueError("PAGE footer relationship is missing")
    footer_rid = footer_rids[0]
    remove_child(front_sect, "w:footerReference")
    front_footer = OxmlElement("w:footerReference")
    front_footer.set(qn("w:type"), "default")
    front_footer.set(qn("r:id"), footer_rid)
    front_sect.insert(0, front_footer)

    # Insert a cover-only section break after the second cover and remove footer linkage.
    cover_date_paras = [
        child for child in body.iterchildren()
        if child.tag == qn("w:p") and para_text(child) == "TP. HỒ CHÍ MINH, 2026"
    ]
    if len(cover_date_paras) < 2:
        raise ValueError("Second cover date paragraph is missing")
    cover_end = cover_date_paras[1]
    cover_ppr = get_or_add_ppr(cover_end)
    old = cover_ppr.find(qn("w:sectPr"))
    if old is not None:
        cover_ppr.remove(old)
    cover_sect = copy.deepcopy(front_sect)
    remove_child(cover_sect, "w:footerReference")
    remove_child(cover_sect, "w:headerReference")
    set_pg_num_type(cover_sect)
    cover_ppr.append(cover_sect)

    # Main matter uses Arabic numbering from 1 and the same PAGE footer.
    final_sect = body.find(qn("w:sectPr"))
    if final_sect is None:
        raise ValueError("Final section properties are missing")
    set_pg_num_type(final_sect, None, 1)
    remove_child(final_sect, "w:footerReference")
    final_footer = OxmlElement("w:footerReference")
    final_footer.set(qn("w:type"), "default")
    final_footer.set(qn("r:id"), footer_rid)
    final_sect.insert(0, final_footer)


def main(source_path, template_path, output_path):
    source = Path(source_path)
    template = Path(template_path)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = Document(source)
    ref = Document(template)
    normalize_doc(doc, ref)
    repair_sections(doc)
    settings = doc.settings.element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")
    doc.save(output)
    print(output)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
