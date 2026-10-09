from copy import deepcopy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.text.paragraph import Paragraph


SRC = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa.docx")
OUT = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh.docx")


def insert_paragraph_after(paragraph, text="", style=None):
    new_p = OxmlElement("w:p")
    paragraph._p.addnext(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if style:
        new_para.style = style
    if text:
        new_para.add_run(text)
    return new_para


def insert_paragraph_before(paragraph, text="", style=None):
    new_p = OxmlElement("w:p")
    paragraph._p.addprevious(new_p)
    new_para = Paragraph(new_p, paragraph._parent)
    if style:
        new_para.style = style
    if text:
        new_para.add_run(text)
    return new_para


def insert_paragraph_after_element(element, parent, text="", style=None):
    new_p = OxmlElement("w:p")
    element.addnext(new_p)
    new_para = Paragraph(new_p, parent)
    if style:
        new_para.style = style
    if text:
        new_para.add_run(text)
    return new_para


def set_text(paragraph, text):
    paragraph.clear()
    paragraph.add_run(text)


def clone_run_style(src_run, dst_run):
    if src_run._r.rPr is not None:
        dst_run._r.insert(0, deepcopy(src_run._r.rPr))


def add_bold_lead(paragraph, lead, rest):
    paragraph.clear()
    r1 = paragraph.add_run(lead)
    r1.bold = True
    paragraph.add_run(rest)


doc = Document(SRC)

for para in doc.paragraphs:
    text = " ".join(para.text.split())
    if text == "TÓM TẮT ĐỒ ÁN NGÀNH":
        tom_tat_heading = para
    if text == "ABSTRACT":
        abstract_heading = para

paragraphs = doc.paragraphs

# Align Vietnamese summary and English abstract.
set_text(
    paragraphs[69],
    "Đồ án “Xây dựng hệ thống giám sát giao dịch tài chính trực tuyến và cảnh báo giao dịch bất thường” xây dựng một hệ thống thử nghiệm hỗ trợ giám sát gần thời gian thực đối với các dấu hiệu rửa tiền, gian lận giao dịch và chiếm đoạt tài khoản. Hệ thống tiếp nhận giao dịch và sự kiện xác thực, xây dựng ngữ cảnh từ khách hàng, tài khoản, thiết bị và lịch sử hoạt động, sau đó đánh giá bằng bộ 12 quy tắc có quản lý phiên bản. Mỗi kết quả chấm điểm lưu lại quy tắc đã khớp, tham số, bằng chứng và phần giải thích để người dùng có thể kiểm tra căn cứ cảnh báo.",
)
set_text(
    paragraphs[70],
    "Sản phẩm tổ chức quy trình nghiệp vụ cho ba vai trò: Analyst, Compliance Officer và Administrator. Quy trình liên kết cảnh báo với hồ sơ điều tra, bằng chứng, quyết định phê duyệt và báo cáo STR/SAR mô phỏng nội bộ. Kiến trúc sử dụng FastAPI, PostgreSQL, Redis Streams, WebSocket và React để tách tiếp nhận dữ liệu khỏi chấm điểm nền, hỗ trợ retry, truy vết phiên bản và nhật ký kiểm toán. Phần đánh giá sử dụng dữ liệu tổng hợp có nhãn để kiểm tra chức năng và khả năng phát hiện trong các kịch bản đã thiết kế; kết quả chưa thay thế cho đánh giá trên dữ liệu ngân hàng thật hoặc kiểm thử hiệu năng quy mô lớn.",
)
set_text(
    paragraphs[84],
    "The project “Development of an Online Financial Transaction Monitoring System and Abnormal Transaction Alerting” builds an experimental web-based system for near-real-time monitoring of signals related to money laundering, transaction fraud, and account takeover. The system ingests transaction and authentication events, constructs context from customers, accounts, devices, and historical behavior, and evaluates each transaction through a version-controlled set of 12 rules. Each scoring result stores matched rules, parameters, evidence, and explanations so that alerts can be reviewed rather than treated as opaque automated conclusions.",
)
set_text(
    paragraphs[85],
    "The implementation also defines an operational workflow for Analysts, Compliance Officers, and Administrators, connecting alerts with investigation cases, evidence, approval decisions, audit logs, and simulated STR/SAR reports. The architecture combines FastAPI, PostgreSQL, Redis Streams, WebSocket, and React to separate ingestion from background scoring and to support idempotency, retry, version tracing, and evidence integrity checks. The evaluation uses labeled synthetic scenarios to measure detection behavior in the designed test cases; the results do not represent production accuracy on real banking data or large-scale performance testing.",
)

# Replace chapter 3 title everywhere it appears, including body outline and TOC text if static.
old_ch3 = "Chương 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG GIÁM SÁT GIAO DỊCH TÀI CHÍNH TRỰC TUYẾN VÀ CẢNH BÁO GIAO DỊCH BẤT THƯỜNG"
new_ch3 = "Chương 3. PHÂN TÍCH VÀ TRIỂN KHAI HỆ THỐNG"
for para in doc.paragraphs:
    if old_ch3 in para.text:
        set_text(para, para.text.replace(old_ch3, new_ch3))
    if para.text.startswith("Chương 3. HỆ THỐNG GIÁM SÁT GIAO DỊCH"):
        set_text(
            para,
            "Chương 3. PHÂN TÍCH VÀ TRIỂN KHAI HỆ THỐNG. Chương này trình bày kiến trúc, use case, mô hình dữ liệu, quy trình nghiệp vụ, giao diện theo vai trò và kết quả triển khai của hệ thống. Phần cuối chương đối chiếu sản phẩm với bộ kiểm thử phần mềm và bộ kịch bản synthetic có nhãn.",
        )

# Strengthen heuristic explanation in Chapter 2.
set_text(
    paragraphs[299],
    "Cấu hình mặc định sử dụng hệ số 1,0 cho nhóm giám sát giao dịch, 0,8 cho nhóm phát hiện gian lận và 1,4 cho tín hiệu danh sách theo dõi. Các hệ số này là tham số thử nghiệm theo kinh nghiệm thiết kế để phản ánh mức ưu tiên tương đối trong mô hình demo; chúng chưa được học, tối ưu hoặc chứng minh từ dữ liệu vận hành thực tế.",
)
set_text(
    paragraphs[305],
    "Hệ số m lần lượt nhận giá trị 1,00; 1,15 và 1,35 đối với khách hàng có mức rủi ro thấp, trung bình và cao. Đây cũng là hệ số heuristic nhằm làm tăng mức ưu tiên rà soát đối với nhóm khách hàng rủi ro cao hơn, không phải ước lượng xác suất được hiệu chỉnh bằng dữ liệu có nhãn. Điểm sau khi tính được làm tròn đến hai chữ số thập phân.",
)

# Insert Chapter 1 contribution section before the report layout section.
layout_heading = next(p for p in doc.paragraphs if p.text.strip() == "1.7. Bố cục báo cáo")
contrib_h = insert_paragraph_before(layout_heading, "1.7. Đóng góp chính của đồ án", "Heading 2")
p = insert_paragraph_after(
    contrib_h,
    "Từ mục tiêu và phạm vi trên, đồ án có bốn đóng góp chính. Thứ nhất, hệ thống hiện thực hóa mô hình giám sát gần thời gian thực theo hướng tách tiếp nhận giao dịch khỏi tiến trình chấm điểm nền, giúp giao dịch được ghi nhận trước khi xử lý bất đồng bộ. Thứ hai, đồ án xây dựng bộ 12 quy tắc có giải thích, bao gồm bảy quy tắc giám sát giao dịch và năm quy tắc phát hiện gian lận; mỗi lượt khớp lưu phiên bản, tham số và bằng chứng. Thứ ba, sản phẩm tổ chức workflow Analyst - Compliance Officer - Administrator, bảo đảm phân tách trách nhiệm giữa người phân tích, người phê duyệt và người quản trị. Thứ tư, hệ thống bổ sung cơ chế truy vết cấu hình, versioning, idempotency, retry, dead-letter và kiểm tra toàn vẹn bằng chứng để hỗ trợ tái lập quyết định sau khi dữ liệu hoặc cấu hình thay đổi.",
    "Normal",
)
old_layout = next(p for p in doc.paragraphs if p.text.strip() == "1.7. Bố cục báo cáo")
set_text(old_layout, "1.8. Bố cục báo cáo")

# Insert synthetic evaluation before current operations/recovery section.
ops_heading = next(p for p in doc.paragraphs if p.text.strip() == "3.7.4. Vận hành và phục hồi sau lỗi")
eval_h = insert_paragraph_before(ops_heading, "3.7.4. Đánh giá khả năng phát hiện trên kịch bản synthetic", "Heading 3")
p1 = insert_paragraph_after(
    eval_h,
    "Ngoài kiểm thử phần mềm, đề tài bổ sung một phép đánh giá thực nghiệm nhỏ trên bộ dữ liệu tổng hợp có ground truth. Bộ đánh giá gồm 20 kịch bản được sinh từ cùng generator của dự án: 13 kịch bản bất thường chính tương ứng với các mẫu TM/FRD, 3 kịch bản hợp lệ đối chứng và 4 kịch bản hợp lệ nhưng dễ gây cảnh báo sai. Nhãn ground truth chỉ được lưu trong tệp đánh giá, không được nạp vào cơ sở dữ liệu nghiệp vụ, vì vậy rule engine vẫn phải tự tạo kết quả từ dữ liệu đầu vào.",
    "Normal",
)
p2 = insert_paragraph_after(
    p1,
    "Với cấu hình mặc định, hệ thống phát hiện đủ 13/13 kịch bản bất thường chính. Trong 7 kịch bản hợp lệ hoặc dễ nhầm lẫn, 2 kịch bản không tạo cảnh báo và 5 kịch bản tạo cảnh báo. Nếu xem mỗi kịch bản là một mẫu đánh giá nhị phân, ma trận kết quả là TP = 13, FN = 0, TN = 2 và FP = 5. Từ đó, Precision = 13/(13+5) = 72,22%, Recall = 13/(13+0) = 100%, F1-score = 83,87% và False Positive Rate = 5/(5+2) = 71,43%. Kết quả này cho thấy bộ quy tắc bao phủ tốt các mẫu đã thiết kế, nhưng tỷ lệ cảnh báo sai còn cao trên các tình huống hợp lệ giống hành vi rủi ro.",
    "Normal",
)
cap = insert_paragraph_after(
    p2,
    "Bảng 3.13. Kết quả đánh giá phát hiện trên 20 kịch bản synthetic",
    "CaptionBang",
)
tbl = doc.add_table(rows=1, cols=4)
tbl.style = "Table Grid"
hdr = tbl.rows[0].cells
hdr[0].text = "Chỉ số"
hdr[1].text = "Công thức"
hdr[2].text = "Giá trị"
hdr[3].text = "Diễn giải"
rows = [
    ("Precision", "TP/(TP+FP)", "72,22%", "Tỷ lệ cảnh báo đúng trong các kịch bản bị hệ thống gắn cờ."),
    ("Recall", "TP/(TP+FN)", "100%", "Tỷ lệ kịch bản bất thường chính được phát hiện."),
    ("F1-score", "2PR/(P+R)", "83,87%", "Trung bình điều hòa giữa Precision và Recall."),
    ("False Positive Rate", "FP/(FP+TN)", "71,43%", "Tỷ lệ kịch bản hợp lệ hoặc dễ nhầm lẫn vẫn tạo cảnh báo."),
]
for row in rows:
    cells = tbl.add_row().cells
    for i, value in enumerate(row):
        cells[i].text = value
cap._p.addnext(tbl._tbl)
p3 = insert_paragraph_after_element(
    tbl._tbl,
    doc,
    "Các chỉ số trên chỉ phản ánh bộ kịch bản synthetic và cấu hình mặc định. Do tập âm tính còn nhỏ và được thiết kế để kiểm tra các ca dễ nhầm lẫn, False Positive Rate chưa thể suy rộng cho môi trường thật. Tuy nhiên, kết quả giúp chỉ ra hướng cải tiến trực tiếp: cần mở rộng tập âm tính, tách các ca false positive theo từng quy tắc, và hiệu chỉnh trọng số/ngưỡng dựa trên dữ liệu có nhãn độc lập.",
    "Normal",
)

# Add sensitivity note after synthetic evaluation paragraph by finding the FPR paragraph.
for para in doc.paragraphs:
    if para.text.startswith("Các chỉ số trên chỉ phản ánh"):
        insert_paragraph_after(
            para,
            "Thử nghiệm sensitivity được đề xuất thực hiện bằng cách thay đổi từng nhóm tham số quanh cấu hình mặc định, ví dụ giảm/tăng hệ số TM, FRD, WL theo bước 0,1 và thay đổi ngưỡng tạo cảnh báo từ 25 lên 30 hoặc 35 điểm. Khi ngưỡng tăng, số cảnh báo sai dự kiến giảm nhưng có thể làm mất một phần kịch bản biên; khi hệ số WL tăng, các giao dịch liên quan danh sách theo dõi được ưu tiên mạnh hơn. Vì chưa có tập dữ liệu thật đủ lớn, báo cáo chỉ dùng sensitivity để minh họa ảnh hưởng của tham số, không kết luận một cấu hình tối ưu.",
            "Normal",
        )
        break

# Renumber following section headings and old limitation table caption.
for para in doc.paragraphs:
    stripped = para.text.strip()
    if stripped == "3.7.4. Vận hành và phục hồi sau lỗi":
        set_text(para, "3.7.5. Vận hành và phục hồi sau lỗi")
    elif stripped == "3.7.5. Hạn chế còn tồn tại":
        set_text(para, "3.7.6. Hạn chế còn tồn tại")
    elif stripped == "Bảng 3.13. Hạn chế và tác động đối với việc mở rộng hệ thống":
        set_text(para, "Bảng 3.14. Hạn chế và tác động đối với việc mở rộng hệ thống")

doc.save(OUT)
print(OUT)
