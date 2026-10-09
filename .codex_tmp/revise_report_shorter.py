from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


SRC = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh_DungQuyDinh.docx")
OUT = Path(r"E:/OU/YEAR3/DOAN/2354050031_NguyenThanhTrucHa_HoanChinh_RutGon_DungQuyDinh.docx")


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


def replace_text(p, text):
    p.clear()
    p.add_run(text)
    for r in p.runs:
        set_run_font(r, 13)


def delete_paragraph(p):
    element = p._element
    element.getparent().remove(element)


doc = Document(SRC)

replacements = {
    "Sự phát triển của ngân hàng số, ví điện tử và các nền tảng thanh toán trực tuyến đã làm thay đổi hoạt động giao dịch tài chính. Người dùng có thể thực hiện giao dịch liên tục qua nhiều kênh và thiết bị. Sự thuận tiện này làm gia tăng số lượng giao dịch cần xử lý và tạo ra nguồn dữ liệu có tốc độ phát sinh cao. Vì vậy, việc kiểm tra thủ công sau khi giao dịch hoàn tất khó đáp ứng yêu cầu giám sát kịp thời.": "Sự phát triển của ngân hàng số, ví điện tử và các nền tảng thanh toán trực tuyến làm số lượng giao dịch tăng nhanh và phát sinh qua nhiều kênh, thiết bị. Vì vậy, việc rà soát thủ công sau khi giao dịch hoàn tất khó đáp ứng yêu cầu giám sát kịp thời.",
    "Một giao dịch có giá trị lớn chưa đủ để khẳng định có dấu hiệu bất thường. Ngược lại, nhiều giao dịch có giá trị nhỏ vẫn có thể hình thành một mẫu hành vi đáng chú ý nếu chúng được thực hiện liên tiếp hoặc có quan hệ với nhau. Các dấu hiệu như chia nhỏ số tiền, luân chuyển qua nhiều tài khoản, sử dụng thiết bị chưa từng xuất hiện hoặc thay đổi vị trí truy cập cần được xem xét trong bối cảnh lịch sử của khách hàng. Hoạt động giám sát vì thế phải kết hợp dữ liệu giao dịch với thông tin tài khoản, thiết bị, sự kiện xác thực và các quy tắc nghiệp vụ.": "Dấu hiệu bất thường không thể được xác định chỉ từ giá trị của một giao dịch riêng lẻ. Hệ thống cần xem xét giao dịch trong bối cảnh lịch sử, tài khoản, thiết bị, sự kiện xác thực và các quy tắc nghiệp vụ liên quan.",
    "Từ yêu cầu trên, đề tài xây dựng một hệ thống thử nghiệm hỗ trợ giám sát giao dịch và phát hiện dấu hiệu gian lận. Hệ thống tiếp nhận dữ liệu giao dịch từ nguồn nội bộ, xây dựng bối cảnh đánh giá và áp dụng bộ quy tắc có quản lý phiên bản. Kết quả chấm điểm được chuyển thành cảnh báo có giải thích khi đạt ngưỡng cấu hình. Cảnh báo sau đó được xử lý theo quy trình điều tra có phân quyền và có lưu nhật ký kiểm toán.": "Từ yêu cầu trên, đề tài xây dựng một hệ thống thử nghiệm tiếp nhận giao dịch, xây dựng bối cảnh đánh giá, áp dụng bộ quy tắc có phiên bản và tạo cảnh báo có giải thích khi điểm rủi ro đạt ngưỡng cấu hình.",
    "Đề tài được lựa chọn vì bài toán giám sát giao dịch có giá trị nghiên cứu trên phương diện thực tiễn, kỹ thuật và học thuật. Đây là bài toán liên ngành, đòi hỏi sự kết hợp giữa kiến thức nghiệp vụ tài chính với phương pháp thiết kế hệ thống thông tin. Sản phẩm của đề tài không nhằm thay thế chuyên viên nghiệp vụ mà hỗ trợ họ rà soát giao dịch có căn cứ hơn.": "Đề tài được lựa chọn vì bài toán giám sát giao dịch kết hợp yêu cầu nghiệp vụ tài chính với thiết kế hệ thống thông tin. Sản phẩm không thay thế chuyên viên nghiệp vụ mà hỗ trợ họ ưu tiên và rà soát cảnh báo có căn cứ hơn.",
    "Về phương diện thực tiễn, số lượng giao dịch tăng nhanh khiến việc rà soát thủ công toàn bộ dữ liệu trở nên thiếu khả thi. Người thực hiện nghiệp vụ cần một công cụ hỗ trợ sắp xếp cảnh báo theo mức độ ưu tiên. Họ cũng cần tiếp cận thông tin liên quan đến khách hàng, tài khoản, lịch sử giao dịch, thiết bị và lý do tạo cảnh báo trong cùng một không gian làm việc.": "Về thực tiễn, người thực hiện nghiệp vụ cần công cụ sắp xếp cảnh báo theo mức độ ưu tiên và hiển thị cùng lúc thông tin khách hàng, tài khoản, lịch sử giao dịch, thiết bị và lý do tạo cảnh báo.",
    "Bài toán đặt ra là thiết kế một hệ thống có khả năng tiếp nhận và đánh giá giao dịch gần thời gian thực. Hệ thống phải phát hiện được các dấu hiệu bất thường đã xác định mà vẫn duy trì khả năng giải thích và truy vết. Quá trình xử lý cần chịu được trường hợp yêu cầu lặp lại, lỗi tạm thời của hàng đợi và thay đổi cấu hình theo thời gian.": "Bài toán đặt ra là thiết kế hệ thống tiếp nhận và đánh giá giao dịch theo hướng gần thời gian thực, phát hiện các dấu hiệu bất thường đã xác định, đồng thời duy trì khả năng giải thích, truy vết và phục hồi khi có yêu cầu lặp hoặc lỗi tạm thời.",
    "Đầu vào của hệ thống gồm dữ liệu giao dịch và các thông tin bối cảnh liên quan. Mỗi giao dịch có mã định danh, thời điểm phát sinh, số tiền, loại tiền tệ, loại giao dịch và kênh thực hiện. Dữ liệu còn thể hiện tài khoản nguồn, tài khoản nhận, thiết bị và địa chỉ mạng khi có. Bối cảnh đánh giá gồm hồ sơ khách hàng, tuổi tài khoản, lịch sử giao dịch, danh sách theo dõi và sự kiện xác thực.": "Đầu vào của hệ thống gồm dữ liệu giao dịch, tài khoản nguồn/nhận, thiết bị, địa chỉ mạng và các thông tin bối cảnh như hồ sơ khách hàng, tuổi tài khoản, lịch sử giao dịch, danh sách theo dõi và sự kiện xác thực.",
    "Sau khi tiếp nhận, dữ liệu phải được kiểm tra về cấu trúc và mối quan hệ giữa các đối tượng. Hệ thống cần phát hiện trường hợp sử dụng lại mã định danh. Nếu nội dung của yêu cầu không thay đổi, giao dịch đã ghi nhận không được chấm điểm lần thứ hai. Nếu cùng một khóa được gửi với nội dung khác, yêu cầu phải bị từ chối để tránh làm sai lệch dữ liệu.": "Sau khi tiếp nhận, dữ liệu được kiểm tra cấu trúc, quan hệ đối tượng và khóa chống trùng. Yêu cầu lặp lại cùng nội dung không được chấm điểm lần thứ hai; cùng khóa nhưng khác nội dung phải bị từ chối.",
    "Giao dịch hợp lệ được chuyển đến tiến trình xử lý thông qua hàng đợi. Hệ thống xây dựng một tập hợp dữ kiện tại thời điểm đánh giá, sau đó áp dụng các quy tắc đang có hiệu lực. Mỗi lượt đánh giá phải sử dụng một phiên bản cấu hình xác định. Kết quả cần thể hiện điểm rủi ro, mức ưu tiên, quy tắc đã khớp và bằng chứng hỗ trợ.": "Giao dịch hợp lệ được đưa vào hàng đợi để xử lý nền. Mỗi lượt đánh giá sử dụng một phiên bản cấu hình xác định và trả về điểm rủi ro, mức ưu tiên, quy tắc đã khớp cùng bằng chứng hỗ trợ.",
    "Mục tiêu tổng quát của đề tài là xây dựng và kiểm chứng một hệ thống thử nghiệm hỗ trợ giám sát giao dịch dựa trên quy tắc. Các mục tiêu cụ thể gồm:": "Mục tiêu tổng quát của đề tài là xây dựng và kiểm chứng một hệ thống thử nghiệm hỗ trợ giám sát giao dịch dựa trên quy tắc, tập trung vào các mục tiêu cụ thể sau:",
    "Hệ thống sử dụng phương pháp phát hiện dựa trên quy tắc làm cơ chế đánh giá chính. Mỗi quy tắc mô tả một điều kiện nghiệp vụ có thể kiểm chứng từ dữ liệu giao dịch và dữ liệu lịch sử. Khi điều kiện được thỏa mãn, quy tắc tạo ra một kết quả gồm mức đóng góp vào điểm rủi ro, lý do khớp và các tín hiệu liên quan.": "Hệ thống sử dụng phương pháp phát hiện dựa trên quy tắc. Mỗi quy tắc mô tả một điều kiện nghiệp vụ có thể kiểm chứng và khi khớp sẽ tạo ra mức đóng góp vào điểm rủi ro, lý do khớp và các tín hiệu liên quan.",
    "Phương pháp này phù hợp với mục tiêu của đồ án vì ba lý do. Thứ nhất, từng kết quả có thể được giải thích bằng điều kiện cụ thể. Thứ hai, quy tắc và tham số có thể được quản lý theo phiên bản. Thứ ba, quá trình kiểm thử có thể tái lập bằng các bộ dữ liệu đầu vào xác định.": "Phương pháp này phù hợp với đồ án vì kết quả có thể giải thích bằng điều kiện cụ thể, quy tắc có thể quản lý theo phiên bản và kiểm thử có thể tái lập bằng dữ liệu đầu vào xác định.",
    "Mỗi quy tắc chỉ sử dụng phần ngữ cảnh cần thiết. Cách tổ chức này giúp tách hoạt động truy xuất dữ liệu khỏi logic đánh giá. Quy tắc trở thành một hàm xác định trên ngữ cảnh đã chuẩn bị. Nhờ đó, việc kiểm thử từng quy tắc không phụ thuộc trực tiếp vào cơ sở dữ liệu.": "Mỗi quy tắc chỉ sử dụng phần ngữ cảnh cần thiết, nhờ đó tách hoạt động truy xuất dữ liệu khỏi logic đánh giá và giúp kiểm thử quy tắc độc lập hơn với cơ sở dữ liệu.",
    "Nếu thiếu bằng chứng bắt buộc, quy tắc trả về trạng thái không đủ dữ liệu thay vì tự suy đoán. Nguyên tắc này hạn chế cảnh báo được tạo ra từ dữ liệu không hoàn chỉnh. Đồng thời, trạng thái thiếu dữ liệu cung cấp thông tin để đánh giá chất lượng của nguồn dữ liệu.": "Nếu thiếu bằng chứng bắt buộc, quy tắc trả về trạng thái không đủ dữ liệu thay vì tự suy đoán, qua đó hạn chế cảnh báo phát sinh từ dữ liệu không hoàn chỉnh.",
    "Khi giữ nguyên các hệ số và tập dữ kiện, việc bổ sung một mức đóng góp không âm không làm giảm điểm tổng hợp. Điểm được giới hạn trong khoảng từ 0 đến 100 nhờ bước chặn giá trị. Dạng tích trong công thức còn tạo hiệu ứng bão hòa: cùng một mức đóng góp bổ sung sẽ làm điểm tăng ít hơn khi nhiều tín hiệu đã khớp. Những đặc tính này phù hợp với mục đích xếp thứ tự ưu tiên, nhưng không loại bỏ nguy cơ nhiều quy tắc cùng phản ánh một nguyên nhân.": "Công thức bảo đảm điểm không giảm khi có thêm tín hiệu không âm và được giới hạn trong khoảng từ 0 đến 100. Dạng tích tạo hiệu ứng bão hòa, phù hợp với mục đích xếp ưu tiên nhưng vẫn có nguy cơ nhiều quy tắc cùng phản ánh một nguyên nhân.",
    "Khả năng giải thích của hệ thống được hình thành từ ba lớp. Lớp thứ nhất cho biết quy tắc nào đã khớp. Lớp thứ hai chỉ ra dữ liệu và điều kiện dẫn đến kết quả. Lớp thứ ba giải thích cách các mức đóng góp được tổng hợp thành điểm cuối cùng. Ba lớp thông tin hỗ trợ chuyên viên phân tích kiểm tra cảnh báo mà không phải suy luận ngược từ một điểm số duy nhất.": "Khả năng giải thích của hệ thống gồm quy tắc đã khớp, dữ liệu/điều kiện dẫn đến kết quả và cách các mức đóng góp được tổng hợp thành điểm cuối cùng.",
    "Các công nghệ không hoạt động độc lập mà tạo thành một chuỗi xử lý thống nhất. React tiếp nhận thao tác của người dùng và gửi yêu cầu đến FastAPI. FastAPI kiểm tra dữ liệu, thực hiện xác thực và áp dụng quyền truy cập. PostgreSQL lưu giao dịch cùng tác vụ xử lý, đồng thời lưu kết quả quy tắc, cảnh báo, hồ sơ, bằng chứng và nhật ký kiểm toán. Redis hỗ trợ phân phối tác vụ và phát thông báo cập nhật đến giao diện.": "Các công nghệ tạo thành chuỗi xử lý thống nhất: React phục vụ giao diện, FastAPI kiểm tra dữ liệu và quyền truy cập, PostgreSQL lưu dữ liệu nghiệp vụ/truy vết, còn Redis hỗ trợ phân phối tác vụ và thông báo cập nhật.",
    "Sự phân tách trên giúp từng thành phần có trách nhiệm rõ ràng. Đồng thời, kiến trúc cho phép kiểm thử riêng logic quy tắc, dịch vụ giao diện lập trình, quá trình xử lý hàng đợi và luồng thao tác trên giao diện.": "Sự phân tách này giúp từng thành phần có trách nhiệm rõ ràng và thuận lợi cho kiểm thử theo từng lớp.",
    "Các lựa chọn này phù hợp với quy mô đồ án nhưng chưa giải quyết đầy đủ yêu cầu của môi trường vận hành thực tế. Hệ thống chưa đánh giá hiệu năng trên lưu lượng lớn, chưa triển khai dự phòng đa vùng và chưa có cơ chế tự động mở rộng. Việc quản lý bí mật, giám sát vận hành và quy trình sao lưu cũng cần được hoàn thiện nếu triển khai dài hạn.": "Các lựa chọn này phù hợp với quy mô đồ án nhưng chưa thay thế cho thiết kế vận hành thực tế, nơi cần đo tải lớn, dự phòng, tự động mở rộng, quản lý bí mật và quy trình sao lưu đầy đủ.",
}

delete_starts = [
    "Sản phẩm của đề tài được xây dựng dưới dạng ứng dụng hoạt động trên trình duyệt.",
    "Hệ thống được xây dựng trong đề tài giúp liên kết tín hiệu rủi ro với dữ kiện đã tạo ra tín hiệu đó.",
    "Việc giải quyết đồng thời các yêu cầu trên tạo điều kiện vận dụng kiến thức về phát triển ứng dụng trên trình duyệt",
    "Đầu ra trực tiếp của quá trình đánh giá gồm trạng thái xử lý, điểm rủi ro và mức độ ưu tiên.",
    "Bài toán cần giải quyết ba yêu cầu cốt lõi.",
    "PostgreSQL giữ vai trò nguồn dữ liệu có thẩm quyền.",
    "FastAPI là khung phát triển dịch vụ web cho Python.",
    "PostgreSQL cung cấp các đặc tính giao dịch cần thiết",
    "Redis Streams cung cấp luồng thông điệp bền vững",
    "React tổ chức giao diện thành các thành phần độc lập",
    "Docker Compose mô tả các dịch vụ và quan hệ phụ thuộc",
]

for p in list(doc.paragraphs):
    text = " ".join(p.text.split())
    if text in replacements:
        replace_text(p, replacements[text])
    elif any(text.startswith(prefix) for prefix in delete_starts):
        delete_paragraph(p)

# Make list of figures/tables entries not bold.
in_fig_list = False
in_tbl_list = False
for p in doc.paragraphs:
    text = p.text.strip()
    if text == "DANH MỤC HÌNH VẼ":
        in_fig_list = True
        in_tbl_list = False
        for r in p.runs:
            set_run_font(r, 13, bold=False)
        continue
    if text == "DANH MỤC BẢNG":
        in_fig_list = False
        in_tbl_list = True
        for r in p.runs:
            set_run_font(r, 13, bold=False)
        continue
    if text == "MỞ ĐẦU":
        in_fig_list = in_tbl_list = False
    if in_fig_list or in_tbl_list:
        for r in p.runs:
            set_run_font(r, 13, bold=False)

# Normalize all table text to report body formatting.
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

doc.save(OUT)
print(OUT)
