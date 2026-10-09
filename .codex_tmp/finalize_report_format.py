from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


SRC = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh.docx")
OUT = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh_DungQuyDinh.docx")


def set_run_font(run, name="Times New Roman", size=13):
    run.font.name = name
    run.font.size = Pt(size)
    if run._element.rPr is None:
        run._element.get_or_add_rPr()
    rfonts = run._element.rPr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        run._element.rPr.append(rfonts)
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(key), name)


def set_style_font(style, size=13, bold=None):
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    if bold is not None:
        style.font.bold = bold
    rpr = style._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(key), "Times New Roman")


def delete_paragraph(paragraph):
    p = paragraph._element
    p.getparent().remove(p)


def replace_text(paragraph, text):
    paragraph.clear()
    paragraph.add_run(text)


def set_tbl_no_split(table):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        trpr = row._tr.get_or_add_trPr()
        cant_split = trpr.find(qn("w:cantSplit"))
        if cant_split is None:
            trpr.append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
                p.paragraph_format.space_after = Pt(3)
                for run in p.runs:
                    set_run_font(run, size=12)


doc = Document(SRC)

# A4, margins: left 3 cm, right/top/bottom 2 cm.
for section in doc.sections:
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(3)
    section.right_margin = Cm(2)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(2)

# Base styles.
for name in ("Normal", "List Paragraph", "Bibliography"):
    if name in doc.styles:
        set_style_font(doc.styles[name], 13, None)
        pf = doc.styles[name].paragraph_format
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        pf.space_after = Pt(6)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

for name, size in (("Title", 16), ("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 13)):
    if name in doc.styles:
        set_style_font(doc.styles[name], size, True)
        pf = doc.styles[name].paragraph_format
        pf.space_before = Pt(6 if name != "Heading 1" else 0)
        pf.space_after = Pt(6)
        pf.keep_with_next = True
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

for name in ("Caption", "CaptionBang", "CaptionHinh", "Tieu de giao dien"):
    if name in doc.styles:
        set_style_font(doc.styles[name], 13, True if name == "Tieu de giao dien" else None)
        pf = doc.styles[name].paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before = Pt(3)
        pf.space_after = Pt(6)
        pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE

# Paragraph-level cleanup and content corrections.
for p in list(doc.paragraphs):
    text = " ".join(p.text.split())
    if text == "Hình .":
        delete_paragraph(p)
        continue
    if text.startswith("Đề tài chưa đánh giá độ chính xác, độ bao phủ hoặc tỷ lệ cảnh báo sai trên dữ liệu vận hành."):
        replace_text(
            p,
            "Đề tài chưa đánh giá độ chính xác, độ bao phủ hoặc tỷ lệ cảnh báo sai trên dữ liệu vận hành của ngân hàng. Tuy nhiên, báo cáo bổ sung một bộ kịch bản synthetic có ground truth để tính Precision, Recall, F1-score và False Positive Rate trong phạm vi dữ liệu mô phỏng. Kết quả này chỉ phản ánh các kịch bản đã thiết kế, chưa chứng minh bộ quy tắc có khả năng phát hiện đầy đủ các hành vi mới hoặc duy trì hiệu quả khi đặc điểm giao dịch thực tế thay đổi.",
        )
    if text.startswith("Như vậy, phạm vi của đề tài kết thúc ở mức kiểm chứng chức năng"):
        replace_text(
            p,
            "Như vậy, phạm vi của đề tài kết thúc ở mức kiểm chứng chức năng, kiến trúc, khả năng truy vết và đánh giá phát hiện trên dữ liệu tổng hợp có nhãn. Dữ liệu thật, tích hợp bên ngoài, hiệu năng quy mô lớn và an toàn vận hành chưa thuộc phạm vi thực hiện.",
        )

for p in doc.paragraphs:
    style = p.style.name
    fmt = p.paragraph_format
    if style == "Heading 1":
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        fmt.page_break_before = True
    elif style in ("Heading 2", "Heading 3", "Tieu de giao dien"):
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    elif style in ("Caption", "CaptionBang", "CaptionHinh"):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fmt.keep_with_next = style == "CaptionBang"
        fmt.keep_together = True
    elif style.startswith("toc"):
        # TOC/List entries should keep their original alignment and leader tabs.
        pass
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if not style.startswith("toc"):
        fmt.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
        fmt.space_after = Pt(6)
    for run in p.runs:
        # Keep cover/title sizes larger through styles; normalize body runs.
        if style == "Heading 1":
            set_run_font(run, size=16)
            run.bold = True
        elif style == "Heading 2":
            set_run_font(run, size=14)
            run.bold = True
        elif style == "Heading 3":
            set_run_font(run, size=13)
            run.bold = True
        elif style in ("Caption", "CaptionBang", "CaptionHinh", "Normal", "List Paragraph", "Bibliography"):
            set_run_font(run, size=13)

for table in doc.tables:
    set_tbl_no_split(table)

doc.save(OUT)
print(OUT)
