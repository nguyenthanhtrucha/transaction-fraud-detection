from collections import Counter
from docx import Document

path = r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh.docx"
doc = Document(path)

print("paragraphs", len(doc.paragraphs), "tables", len(doc.tables), "sections", len(doc.sections))
print("styles", Counter(p.style.name for p in doc.paragraphs).most_common(20))
for i, p in enumerate(doc.paragraphs):
    t = " ".join(p.text.split())
    if not t:
        continue
    if p.style.name.startswith("Heading") or any(t.startswith(x) for x in ("Chương", "Bảng", "Hình", "Đoạn mã")):
        print(i, p.style.name, t[:180])
