"""Vietnamese reference lists used by the generators (names, phones, places, merchants).

Name/phone/place formats follow real Vietnamese conventions; every person and
business produced from these lists is fictional. Weights are rough demo
assumptions, not statistics.
"""
import unicodedata

# ---------------------------------------------------------------------------
# Họ tên
# ---------------------------------------------------------------------------
SURNAMES = [
    ('Nguyễn', 38), ('Trần', 11), ('Lê', 9.5), ('Phạm', 7), ('Hoàng', 3.5), ('Huỳnh', 1.6),
    ('Phan', 4.5), ('Vũ', 2.4), ('Võ', 1.5), ('Đặng', 2.1), ('Bùi', 2), ('Đỗ', 1.4),
    ('Hồ', 1.3), ('Ngô', 1.3), ('Dương', 1), ('Lý', 0.5), ('Đinh', 0.8), ('Trương', 0.9),
    ('Lương', 0.4), ('Mai', 0.4), ('Tô', 0.3), ('Cao', 0.4), ('Lâm', 0.4), ('Hà', 0.5),
]
# Miền Nam dùng Huỳnh/Võ nhiều hơn Hoàng/Vũ.
SOUTHERN_PROVINCES = {'56', '66', '68', '75', '79', '80', '82', '86', '91', '92', '96', '52', '51'}

MIDDLE_MALE = ['Văn', 'Hữu', 'Đức', 'Minh', 'Quang', 'Thành', 'Công', 'Quốc', 'Tuấn', 'Hoàng', 'Gia',
               'Anh', 'Đình', 'Xuân', 'Trọng', 'Ngọc', 'Bảo', 'Nhật']
MIDDLE_FEMALE = ['Thị', 'Ngọc', 'Thu', 'Thanh', 'Mai', 'Kim', 'Phương', 'Bảo', 'Khánh', 'Hồng', 'Minh',
                 'Thùy', 'Diệu', 'Hoài', 'Mỹ', 'Tường']
GIVEN_MALE = ['An', 'Bảo', 'Bình', 'Cường', 'Dũng', 'Duy', 'Đạt', 'Hải', 'Hiếu', 'Hùng', 'Huy', 'Khang',
              'Khoa', 'Kiên', 'Long', 'Minh', 'Nam', 'Nghĩa', 'Phát', 'Phong', 'Phúc', 'Quân', 'Sơn', 'Tài',
              'Thắng', 'Thịnh', 'Toàn', 'Trung', 'Tú', 'Tuấn', 'Việt', 'Vinh', 'Hưng', 'Lộc', 'Thái', 'Khôi']
GIVEN_FEMALE = ['Anh', 'Châu', 'Chi', 'Diệp', 'Dung', 'Giang', 'Hà', 'Hạnh', 'Hằng', 'Hiền', 'Hoa',
                'Hương', 'Lan', 'Liên', 'Linh', 'Loan', 'Mai', 'My', 'Nga', 'Ngân', 'Nhung', 'Oanh', 'Phương',
                'Quyên', 'Thảo', 'Thủy', 'Trang', 'Trâm', 'Uyên', 'Vân', 'Vy', 'Yến', 'Ngọc', 'Tâm', 'Hân']

# ---------------------------------------------------------------------------
# Tỉnh/thành (mã theo QĐ 19/2025/QĐ-TTg) — trọng số phân bố khách hàng (giả định demo)
# ---------------------------------------------------------------------------
PROVINCE_WEIGHTS = {
    '79': 18, '01': 14, '31': 5, '75': 5, '24': 4, '38': 4, '40': 4, '48': 3, '92': 3, '91': 4,
    '82': 3, '56': 3, '68': 3, '52': 3, '66': 3, '22': 2, '19': 2, '25': 3, '33': 3, '37': 3,
    '80': 3, '86': 3, '96': 2, '46': 1.5, '51': 2, '44': 2, '42': 1.5, '15': 1, '08': 1,
    '14': 1, '20': 1, '04': 0.5, '11': 0.5, '12': 0.5,
}
PROVINCE_NAMES = {
    '01': 'Hà Nội', '04': 'Cao Bằng', '08': 'Tuyên Quang', '11': 'Điện Biên', '12': 'Lai Châu',
    '14': 'Sơn La', '15': 'Lào Cai', '19': 'Thái Nguyên', '20': 'Lạng Sơn', '22': 'Quảng Ninh',
    '24': 'Bắc Ninh', '25': 'Phú Thọ', '31': 'Hải Phòng', '33': 'Hưng Yên', '37': 'Ninh Bình',
    '38': 'Thanh Hóa', '40': 'Nghệ An', '42': 'Hà Tĩnh', '44': 'Quảng Trị', '46': 'Huế',
    '48': 'Đà Nẵng', '51': 'Quảng Ngãi', '52': 'Gia Lai', '56': 'Khánh Hòa', '66': 'Đắk Lắk',
    '68': 'Lâm Đồng', '75': 'Đồng Nai', '79': 'Hồ Chí Minh', '80': 'Tây Ninh', '82': 'Đồng Tháp',
    '86': 'Vĩnh Long', '91': 'An Giang', '92': 'Cần Thơ', '96': 'Cà Mau',
}

# ---------------------------------------------------------------------------
# Số điện thoại di động (10 chữ số, đầu số theo nhà mạng sau chuyển đổi 2018)
# ---------------------------------------------------------------------------
MOBILE_PREFIXES = [
    # Viettel
    ('086', 5), ('096', 6), ('097', 6), ('098', 6), ('032', 4), ('033', 4), ('034', 4), ('035', 4),
    ('036', 4), ('037', 4), ('038', 4), ('039', 4),
    # VinaPhone
    ('088', 3), ('091', 4), ('094', 4), ('081', 3), ('082', 3), ('083', 3), ('084', 3), ('085', 3),
    # MobiFone
    ('089', 3), ('090', 4), ('093', 4), ('070', 2), ('076', 2), ('077', 2), ('078', 2), ('079', 2),
    # Vietnamobile, Gmobile
    ('092', 1), ('056', 1), ('058', 1), ('099', 0.5), ('059', 0.5),
]

MOBILE_OS = [('Android 16', 25), ('Android 15', 30), ('Android 14', 12), ('iOS 26', 20), ('iOS 18', 13)]
WEB_OS = [('Windows 11', 60), ('Windows 10', 20), ('macOS 26', 20)]

# ---------------------------------------------------------------------------
# Nghề nghiệp / chân dung khách hàng cá nhân (thu nhập tháng: giả định demo, VND)
# ---------------------------------------------------------------------------
PERSONAS = {
    # key: (nghề nghiệp hiển thị, tỉ trọng, thu nhập min, max, tuổi min, max, có lương từ doanh nghiệp)
    'office':    ('Nhân viên văn phòng', 28, 11_000_000, 25_000_000, 23, 45, True),
    'factory':   ('Công nhân', 14, 7_000_000, 10_500_000, 20, 45, True),
    'student':   ('Sinh viên', 11, 3_000_000, 6_000_000, 18, 23, False),
    'teacher':   ('Giáo viên', 7, 8_000_000, 15_000_000, 25, 58, True),
    'trader':    ('Tiểu thương', 8, 15_000_000, 45_000_000, 28, 60, False),
    'engineer':  ('Kỹ sư phần mềm', 8, 25_000_000, 60_000_000, 23, 42, True),
    'retiree':   ('Hưu trí', 9, 4_000_000, 9_000_000, 60, 78, False),
    'driver':    ('Tài xế công nghệ', 7, 8_000_000, 15_000_000, 22, 50, False),
    'freelance': ('Lao động tự do', 5, 7_000_000, 25_000_000, 22, 50, False),
    'doctor':    ('Bác sĩ', 3, 18_000_000, 45_000_000, 27, 60, True),
}

BUSINESS_BRANDS = ['An Phú Gia', 'Minh Khang', 'Thành Công Việt', 'Hưng Phát', 'Phúc An', 'Tân Đại Dương',
                   'Sao Mai', 'Hoàng Long', 'Đông Á Xanh', 'Việt Thịnh', 'Lộc Phát', 'Trường Sơn',
                   'Bình Minh', 'Nam Tiến', 'Hải Đăng', 'Thiên Phú', 'Kim Ngân', 'Bảo Tín', 'Quang Minh',
                   'Đại Việt Xanh', 'Hòa Phát Đạt', 'Nhật Quang', 'Thái Bình Dương', 'Phương Đông']
BUSINESS_INDUSTRIES = ['Thương mại Dịch vụ', 'Xây dựng', 'Vận tải', 'Thực phẩm', 'Công nghệ', 'May mặc',
                       'Logistics', 'Dược phẩm', 'Điện tử', 'Du lịch', 'Nội thất', 'Nông sản']

# Hộ kinh doanh / cửa hàng nhận thanh toán QR/thẻ: (loại, mẫu tên, số tiền min, max)
MERCHANT_KINDS = [
    ('CAFE', 'Cà phê {name}', 25_000, 85_000, 18),
    ('FOOD', 'Quán cơm {name}', 30_000, 150_000, 18),
    ('NOODLE', 'Phở {name}', 40_000, 120_000, 8),
    ('GROCERY', 'Tạp hóa {name}', 50_000, 700_000, 16),
    ('MART', 'Cửa hàng tiện lợi {name}', 30_000, 450_000, 10),
    ('PHARMACY', 'Nhà thuốc {name}', 40_000, 450_000, 7),
    ('FUEL', 'Cửa hàng xăng dầu {name}', 60_000, 400_000, 7),
    ('FASHION', 'Shop thời trang {name}', 150_000, 1_500_000, 6),
    ('RESTAURANT', 'Nhà hàng {name}', 300_000, 3_000_000, 5),
    ('ELECTRONICS', 'Điện máy {name}', 800_000, 15_000_000, 3),
]

# Đơn vị thu hộ hoá đơn (tên hư cấu): (loại, tên, số tiền min, max)
BILLERS = [
    ('ELECTRICITY', 'Công ty Điện lực Phương Nam', 250_000, 1_600_000),
    ('WATER', 'Công ty Cấp nước Sông Xanh', 80_000, 320_000),
    ('INTERNET', 'Công ty Viễn thông Sao Việt', 165_000, 330_000),
    ('MOBILE', 'Công ty Viễn thông Di động Kết Nối', 100_000, 450_000),
    ('TV', 'Công ty Truyền hình Cáp Phương Đông', 120_000, 280_000),
]
BILL_LABEL = {'ELECTRICITY': 'tien dien', 'WATER': 'tien nuoc', 'INTERNET': 'cuoc internet',
              'MOBILE': 'cuoc di dong', 'TV': 'cuoc truyen hinh'}

P2P_DESCRIPTIONS = ['chuyen tien', 'ck tien an', 'tra tien nha thang {month}', 'gui me tieu', 'gui bo me',
                    'hoan tien', 'tien dien nuoc phong tro', 'chia tien an nhom', 'tra no', 'tien hoc them',
                    'mung sinh nhat', 'gop quy lop', 'tien xe thang {month}', 'ung tien']

# Mức phân bố giờ giao dịch theo giờ Việt Nam (0..23) — giả định demo.
HOUR_WEIGHTS = [0.4, 0.25, 0.15, 0.1, 0.15, 0.4, 1.2, 2.5, 3.5, 4.2, 4.5, 5.5,
                6.0, 4.8, 4.0, 4.2, 4.6, 5.2, 6.0, 6.5, 6.2, 5.0, 3.0, 1.4]

# Staff nội bộ demo: (username theo quy ước tên + chữ cái đầu họ/đệm, họ tên, vai trò, nhóm)
STAFF = [
    ('mainth', 'Nguyễn Thanh Mai', 'ANALYST', 'Phòng Giám sát giao dịch'),
    ('baotq', 'Trần Quốc Bảo', 'ANALYST', 'Phòng Giám sát giao dịch'),
    ('phuclh', 'Lê Hoàng Phúc', 'ANALYST', 'Phòng Giám sát giao dịch'),
    ('trangpt', 'Phạm Thu Trang', 'ANALYST', 'Phòng Giám sát giao dịch'),
    ('khoavm', 'Võ Minh Khoa', 'COMPLIANCE_OFFICER', 'Khối Tuân thủ – Phòng, chống rửa tiền'),
    ('handn', 'Đặng Ngọc Hân', 'COMPLIANCE_OFFICER', 'Khối Tuân thủ – Phòng, chống rửa tiền'),
    ('longhd', 'Hoàng Đức Long', 'ADMIN', 'Trung tâm Công nghệ thông tin'),
]


def ascii_fold(text: str) -> str:
    """'Nguyễn Thị Ánh' -> 'Nguyen Thi Anh' (nội dung chuyển khoản, email)."""
    text = text.replace('đ', 'd').replace('Đ', 'D')
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')
