from docx import Document

path = r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa.docx"
doc = Document(path)

needles = [
    "abstract",
    "tóm tắt",
    "tom tat",
    "chương 1",
    "chuong 1",
    "chương 3",
    "chuong 3",
    "đánh giá",
    "danh gia",
    "thời gian thực",
    "trọng số",
    "precision",
    "kết luận",
    "hạn chế",
]

for i, para in enumerate(doc.paragraphs):
    text = " ".join(para.text.split())
    if not text:
        continue
    low = text.lower()
    if any(n in low for n in needles):
        print(i, para.style.name, text[:260])
