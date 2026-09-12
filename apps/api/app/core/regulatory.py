"""Legal / regulatory reference values (Vietnam), kept apart from detection settings.

These numbers come from legal documents and change only when the law changes
(update here with the new citation and effective date). They are NOT alert
thresholds: a transaction above a reporting level is not suspicious by itself,
and suspicious activity below it must still be detected. Detection thresholds
live in ``rules.parameters`` / ``system_config`` and are tuned by an Admin.
See database/README.md for the full classification.
"""
from decimal import Decimal

# Giao dịch có giá trị lớn phải báo cáo: tiền mặt (VND hoặc ngoại tệ quy đổi), cộng dồn
# một hoặc nhiều lần trong một ngày. Điều 25 Luật PCRT 2022; QĐ 11/2023/QĐ-TTg, hiệu lực 01/12/2023.
LVTR_CASH_DAILY_VND = Decimal('400000000')

# Báo cáo giao dịch chuyển tiền điện tử trong nước từ 500 triệu đồng/giao dịch.
# Thông tư 27/2025/TT-NHNN, hiệu lực 01/11/2025 (thay Thông tư 09/2023/TT-NHNN).
EFT_DOMESTIC_VND = Decimal('500000000')

# Chuyển tiền điện tử quốc tế từ 1.000 USD (TT 27/2025/TT-NHNN). Mô hình hệ thống giám sát giao dịch và phát hiện gian lận hiện chỉ
# gồm khách hàng nội bộ nên chưa phát sinh cờ này; giữ để tham chiếu.
EFT_INTERNATIONAL_USD = Decimal('1000')

# Xác thực sinh trắc học với giao dịch trực tuyến trên 10 triệu đồng/lần hoặc khi tổng
# trong ngày từ 20 triệu đồng. Quyết định 2345/QĐ-NHNN, hiệu lực 01/07/2024.
ONLINE_BIOMETRIC_PER_TX_VND = Decimal('10000000')
ONLINE_BIOMETRIC_DAILY_VND = Decimal('20000000')

# Tổng hạn mức giao dịch ví điện tử cá nhân tại một tổ chức: 100 triệu đồng/tháng.
# Thông tư 40/2024/TT-NHNN, hiệu lực 17/07/2024.
EWALLET_MONTHLY_LIMIT_VND = Decimal('100000000')

# Chuyển nhanh NAPAS 247: dưới 500 triệu đồng/giao dịch; từ 21/04/2026 nhiều ngân hàng dừng
# tự động chia nhỏ lệnh lớn hơn (xử lý qua kênh thường).
NAPAS_FAST_TRANSFER_LIMIT_VND = Decimal('500000000')

CASH_TYPES = frozenset({'CASH_DEPOSIT', 'CASH_WITHDRAWAL'})
# Loại giao dịch được coi là chuyển tiền điện tử cho mục đích báo cáo.
ELECTRONIC_TRANSFER_TYPES = frozenset({'TRANSFER', 'QR_PAYMENT'})

FLAG_LVTR_CASH = 'LVTR_CASH'
FLAG_EFT_DOMESTIC = 'EFT_DOMESTIC'
