from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

PATH = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh_RutGon_DungQuyDinh.docx")


def set_run_font(run, size=13, bold=None):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for key in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(key), "Times New Roman")


doc = Document(PATH)

in_fig_list = in_tbl_list = False
for p in doc.paragraphs:
    text = p.text.strip()
    if text == "DANH MỤC HÌNH VẼ":
        in_fig_list, in_tbl_list = True, False
    elif text == "DANH MỤC BẢNG":
        in_fig_list, in_tbl_list = False, True
    elif text == "MỞ ĐẦU":
        in_fig_list = in_tbl_list = False
    if in_fig_list or in_tbl_list:
        for r in p.runs:
            set_run_font(r, 13, bold=False)

for table in doc.tables:
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row in table.rows:
        trpr = row._tr.get_or_add_trPr()
        if trpr.find(qn("w:cantSplit")) is None:
            trpr.append(OxmlElement("w:cantSplit"))
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
                p.paragraph_format.space_after = Pt(6)
                for r in p.runs:
                    set_run_font(r, 13)

doc.save(PATH)
print(PATH)
