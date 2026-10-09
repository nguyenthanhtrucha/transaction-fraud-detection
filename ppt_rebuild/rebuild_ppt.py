from pathlib import Path
from copy import deepcopy
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

ROOT = Path(r'E:\OU\YEAR3\DOAN\transaction-fraud-detection')
SRC = ROOT / 'Bao_ve_do_an_Giam_sat_giao_dich.pptx'
OUT_DIR = ROOT / 'ppt_rebuild' / 'output'
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / 'Bao_ve_do_an_Giam_sat_giao_dich_hoan_thien_UI.pptx'
prs = Presentation(SRC)
W, H = prs.slide_width, prs.slide_height

NAVY = RGBColor(15, 23, 42)
BLUE = RGBColor(37, 99, 235)
CYAN = RGBColor(6, 182, 212)
RED = RGBColor(220, 38, 38)
AMBER = RGBColor(245, 158, 11)
GREEN = RGBColor(22, 163, 74)
GRAY = RGBColor(100, 116, 139)
LIGHT = RGBColor(248, 250, 252)
BORDER = RGBColor(203, 213, 225)
WHITE = RGBColor(255,255,255)

blank = prs.slide_layouts[0]

def set_text(tf, text, size=18, color=NAVY, bold=False, align=None):
    tf.clear()
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(size)
    p.font.color.rgb = color
    p.font.bold = bold
    if align: p.alignment = align


def box(slide, x, y, w, h, fill=WHITE, line=BORDER, radius=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE, x, y, w, h)
    shp.fill.solid(); shp.fill.fore_color.rgb = fill
    shp.line.color.rgb = line; shp.line.width = Pt(1)
    return shp


def text(slide, s, x, y, w, h, size=18, color=NAVY, bold=False, align=None):
    shp = slide.shapes.add_textbox(x,y,w,h)
    set_text(shp.text_frame, s, size, color, bold, align)
    shp.text_frame.word_wrap = True
    shp.text_frame.margin_left = Pt(4); shp.text_frame.margin_right = Pt(4)
    return shp


def pill(slide, s, x, y, w, h, fill, color=WHITE):
    shp = box(slide,x,y,w,h,fill,fill,True)
    set_text(shp.text_frame, s, 12, color, True, PP_ALIGN.CENTER)
    shp.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    return shp


def title(slide, section, heading, page_no):
    text(slide, section, Inches(.45), Inches(.28), Inches(3.4), Inches(.25), 9, GRAY, True)
    text(slide, heading, Inches(.45), Inches(.58), Inches(9.9), Inches(.48), 24, NAVY, True)
    text(slide, str(page_no), Inches(12.55), Inches(6.85), Inches(.35), Inches(.2), 8, GRAY)


def highlight(slide, x, y, w, h, color=RED, label=None):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x,y,w,h)
    shp.fill.background()
    shp.line.color.rgb = color; shp.line.width = Pt(3)
    if label:
        pill(slide,label,x,y-Inches(.23),Inches(1.5),Inches(.22),color)
    return shp


def mini_sidebar(slide, x, y, h, role):
    box(slide,x,y,Inches(1.75),h,RGBColor(15,23,42),RGBColor(15,23,42),False)
    text(slide,'VIGIL',x+Inches(.16),y+Inches(.15),Inches(1.2),Inches(.3),16,WHITE,True)
    for i,item in enumerate(role):
        col = RGBColor(30,41,59) if i==0 else RGBColor(15,23,42)
        box(slide,x+Inches(.12),y+Inches(.65+i*.42),Inches(1.5),Inches(.3),col,col,True)
        text(slide,item,x+Inches(.22),y+Inches(.705+i*.42),Inches(1.25),Inches(.15),8,WHITE if i==0 else RGBColor(203,213,225),i==0)


def draw_login(slide):
    title(slide,'04 · GIAO DIỆN HỆ THỐNG','Giao diện đăng nhập và phân vai',17)
    # screenshot frame
    x,y,w,h = Inches(.65), Inches(1.28), Inches(7.0), Inches(5.35)
    box(slide,x,y,w,h,RGBColor(8,47,73),RGBColor(8,47,73),True)
    text(slide,'Giám sát giao dịch tài chính',x+Inches(.45),y+Inches(.45),Inches(2.9),Inches(.55),25,WHITE,True)
    text(slide,'Đăng nhập bằng tài khoản nội bộ. Vai trò trả về từ máy chủ quyết định màn hình sau đăng nhập.',x+Inches(.45),y+Inches(1.08),Inches(3.1),Inches(.75),13,RGBColor(207,250,254))
    form = box(slide,x+Inches(3.85),y+Inches(.55),Inches(2.65),Inches(4.15),WHITE,WHITE,True)
    text(slide,'Đăng nhập',x+Inches(4.15),y+Inches(.88),Inches(1.5),Inches(.3),20,NAVY,True)
    text(slide,'Tài khoản',x+Inches(4.15),y+Inches(1.45),Inches(1.2),Inches(.2),9,GRAY,True)
    box(slide,x+Inches(4.15),y+Inches(1.7),Inches(1.95),Inches(.42),LIGHT,BORDER,True)
    text(slide,'mainth',x+Inches(4.25),y+Inches(1.82),Inches(1.1),Inches(.15),10,NAVY)
    text(slide,'Mật khẩu',x+Inches(4.15),y+Inches(2.3),Inches(1.2),Inches(.2),9,GRAY,True)
    box(slide,x+Inches(4.15),y+Inches(2.55),Inches(1.95),Inches(.42),LIGHT,BORDER,True)
    text(slide,'••••••••',x+Inches(4.25),y+Inches(2.67),Inches(1.1),Inches(.15),10,NAVY)
    pill(slide,'Đăng nhập',x+Inches(4.15),y+Inches(3.25),Inches(1.95),Inches(.42),BLUE)
    highlight(slide,x+Inches(4.05),y+Inches(1.33),Inches(2.16),Inches(2.42),AMBER,'Xác thực')
    # right notes
    text(slide,'Điểm cần trình bày',Inches(8.0),Inches(1.35),Inches(3.4),Inches(.3),20,NAVY,True)
    items=[('JWT + phiên làm mới','Access token ngắn hạn; phiên làm mới bị thu hồi khi đăng xuất.'),('Khóa khi đăng nhập sai','Máy chủ kiểm soát số lần sai và trạng thái tài khoản.'),('Điều hướng theo vai trò','Analyst, Compliance Officer và Admin không dùng chung quyền.')] 
    for i,(a,b) in enumerate(items):
        yy=Inches(1.95+i*1.05)
        pill(slide,str(i+1),Inches(8.05),yy,Inches(.32),Inches(.32),BLUE)
        text(slide,a,Inches(8.5),yy-Inches(.02),Inches(3.3),Inches(.25),15,NAVY,True)
        text(slide,b,Inches(8.5),yy+Inches(.28),Inches(3.55),Inches(.42),11,GRAY)


def draw_analyst(slide):
    title(slide,'04 · GIAO DIỆN HỆ THỐNG','Không gian làm việc của Analyst',18)
    x,y,w,h = Inches(.45), Inches(1.18), Inches(8.2), Inches(5.45)
    box(slide,x,y,w,h,LIGHT,BORDER,False); mini_sidebar(slide,x,y,h,['Bảng điều khiển','Cảnh báo','Giao dịch','Vụ việc'])
    text(slide,'Chi tiết cảnh báo ALT-260911-000033',x+Inches(2.0),y+Inches(.18),Inches(3.3),Inches(.28),16,NAVY,True)
    pill(slide,'NGHIÊM TRỌNG',x+Inches(6.3),y+Inches(.18),Inches(1.2),Inches(.28),RED)
    box(slide,x+Inches(2.0),y+Inches(.72),Inches(2.0),Inches(1.25),WHITE,BORDER,True)
    text(slide,'96.32',x+Inches(2.18),y+Inches(.92),Inches(1.1),Inches(.38),32,RED,True)
    text(slide,'/100 điểm rủi ro',x+Inches(2.25),y+Inches(1.38),Inches(1.35),Inches(.2),10,GRAY)
    box(slide,x+Inches(4.25),y+Inches(.72),Inches(3.6),Inches(1.25),WHITE,BORDER,True)
    text(slide,'Quy tắc khớp',x+Inches(4.48),y+Inches(.9),Inches(1.4),Inches(.2),11,GRAY,True)
    pill(slide,'FRD-03 IP mới',x+Inches(4.5),y+Inches(1.22),Inches(1.25),Inches(.28),AMBER)
    pill(slide,'TM-06 watchlist',x+Inches(5.9),y+Inches(1.22),Inches(1.45),Inches(.28),RED)
    box(slide,x+Inches(2.0),y+Inches(2.25),Inches(5.85),Inches(2.45),WHITE,BORDER,True)
    text(slide,'Bằng chứng và bối cảnh',x+Inches(2.25),y+Inches(2.45),Inches(2),Inches(.2),13,NAVY,True)
    for i,s in enumerate(['Thiết bị lạ sau sự kiện xác thực mạnh','IP thuộc khu vực rủi ro','Giao dịch chuyển nhanh sau tiền vào','Khách hàng nằm trong nhóm rủi ro cao']):
        text(slide,'• '+s,x+Inches(2.28),y+Inches(2.85+i*.38),Inches(4.5),Inches(.2),11,GRAY)
    highlight(slide,x+Inches(2.1),y+Inches(.82),Inches(1.55),Inches(.78),RED,'Điểm rủi ro')
    highlight(slide,x+Inches(4.38),y+Inches(1.12),Inches(3.05),Inches(.48),AMBER,'Quy tắc')
    text(slide,'Vai trò',Inches(9.05),Inches(1.42),Inches(2.0),Inches(.25),18,NAVY,True)
    text(slide,'Analyst nhận cảnh báo, đọc bằng chứng, chuyển IN_REVIEW và mở hồ sơ điều tra khi cần. Màn hình ưu tiên khả năng giải thích thay vì chỉ hiển thị điểm số.',Inches(9.05),Inches(1.85),Inches(3.2),Inches(1.2),13,GRAY)


def draw_compliance(slide):
    title(slide,'04 · GIAO DIỆN HỆ THỐNG','Không gian làm việc của Compliance Officer',19)
    x,y,w,h = Inches(.45), Inches(1.18), Inches(8.2), Inches(5.45)
    box(slide,x,y,w,h,LIGHT,BORDER,False); mini_sidebar(slide,x,y,h,['Tổng quan','Chờ phê duyệt','Báo cáo','Kiểm toán'])
    text(slide,'Hồ sơ chờ phê duyệt',x+Inches(2.0),y+Inches(.2),Inches(2.5),Inches(.28),16,NAVY,True)
    for i,case in enumerate(['CASE-260911-0008','CASE-260911-0009','CASE-260912-0001']):
        yy=y+Inches(.78+i*.62)
        box(slide,x+Inches(2.0),yy,Inches(5.8),Inches(.5),WHITE,BORDER,True)
        text(slide,case,x+Inches(2.2),yy+Inches(.13),Inches(1.6),Inches(.16),10,NAVY,True)
        text(slide,'Kết luận đề xuất: CONFIRMED_FRAUD',x+Inches(3.8),yy+Inches(.13),Inches(2.4),Inches(.16),10,GRAY)
        pill(slide,'Duyệt',x+Inches(6.85),yy+Inches(.1),Inches(.65),Inches(.27),GREEN)
    box(slide,x+Inches(2.0),y+Inches(3.05),Inches(5.8),Inches(1.55),WHITE,BORDER,True)
    text(slide,'Kiểm tra trước khi đóng hồ sơ',x+Inches(2.25),y+Inches(3.25),Inches(2.5),Inches(.25),13,NAVY,True)
    text(slide,'Bằng chứng: 2 tệp, SHA-256 hợp lệ\nNgười duyệt khác người mở hồ sơ\nBáo cáo STR/SAR có snapshot dữ liệu',x+Inches(2.25),y+Inches(3.65),Inches(4.3),Inches(.8),11,GRAY)
    highlight(slide,x+Inches(6.75),y+Inches(.7),Inches(.85),Inches(1.8),GREEN,'Nút duyệt')
    highlight(slide,x+Inches(2.12),y+Inches(3.5),Inches(4.65),Inches(.85),AMBER,'Điều kiện')
    text(slide,'Vai trò',Inches(9.05),Inches(1.42),Inches(2.0),Inches(.25),18,NAVY,True)
    text(slide,'Compliance Officer kiểm tra căn cứ do Analyst trình, duyệt hoặc trả hồ sơ. Quy tắc maker-checker giúp tách người điều tra khỏi người phê duyệt.',Inches(9.05),Inches(1.85),Inches(3.25),Inches(1.15),13,GRAY)


def draw_admin(slide):
    title(slide,'04 · GIAO DIỆN HỆ THỐNG','Không gian làm việc của Admin',20)
    x,y,w,h = Inches(.45), Inches(1.18), Inches(8.2), Inches(5.45)
    box(slide,x,y,w,h,LIGHT,BORDER,False); mini_sidebar(slide,x,y,h,['Tổng quan','Quy tắc','Ngưỡng','Người dùng'])
    text(slide,'Ngưỡng và trọng số',x+Inches(2.0),y+Inches(.2),Inches(2.5),Inches(.28),16,NAVY,True)
    for i,(name,val,col) in enumerate([('Tạo cảnh báo',25,BLUE),('Cao',50,AMBER),('Nghiêm trọng',80,RED)]):
        yy=y+Inches(.8+i*.7)
        text(slide,name,x+Inches(2.1),yy,Inches(1.2),Inches(.18),10,GRAY,True)
        box(slide,x+Inches(3.45),yy+Inches(.03),Inches(3.2),Inches(.16),RGBColor(226,232,240),RGBColor(226,232,240),True)
        box(slide,x+Inches(3.45),yy+Inches(.03),Inches(3.2*val/100),Inches(.16),col,col,True)
        text(slide,str(val),x+Inches(6.85),yy-Inches(.03),Inches(.45),Inches(.22),12,NAVY,True)
    box(slide,x+Inches(2.0),y+Inches(3.0),Inches(5.8),Inches(1.25),WHITE,BORDER,True)
    text(slide,'Thay đổi cấu hình',x+Inches(2.25),y+Inches(3.18),Inches(2),Inches(.2),13,NAVY,True)
    text(slide,'Mỗi thay đổi yêu cầu lý do, tạo rule_version mới và lưu trước/sau vào audit log.',x+Inches(2.25),y+Inches(3.55),Inches(4.8),Inches(.45),11,GRAY)
    highlight(slide,x+Inches(3.35),y+Inches(.72),Inches(4.05),Inches(2.05),AMBER,'Ngưỡng')
    highlight(slide,x+Inches(2.14),y+Inches(3.38),Inches(4.95),Inches(.58),RED,'Versioning')
    text(slide,'Vai trò',Inches(9.05),Inches(1.42),Inches(2.0),Inches(.25),18,NAVY,True)
    text(slide,'Admin quản lý quy tắc, ngưỡng, người dùng, watchlist và hàng đợi lỗi. Lượt chấm điểm cũ vẫn truy vết được vì lưu phiên bản cấu hình tại thời điểm xử lý.',Inches(9.05),Inches(1.85),Inches(3.2),Inches(1.25),13,GRAY)

# Insert new login slide before current UI section slide 23 (zero-based 22)
login_slide = prs.slides.add_slide(blank)
draw_login(login_slide)
# Move last slide to index 22
sldIdLst = prs.slides._sldIdLst
new_id = sldIdLst[-1]
sldIdLst.remove(new_id)
sldIdLst.insert(22, new_id)

# Replace old UI text-only slides with visual mockups. After insertion, indices 23,24,25 zero-based become 23-25.
for idx, drawer in [(23, draw_analyst), (24, draw_compliance), (25, draw_admin)]:
    slide = prs.slides[idx]
    # clear all shapes on the slide
    spTree = slide.shapes._spTree
    for shp in list(slide.shapes):
        spTree.remove(shp._element)
    drawer(slide)

# Renumber footer page numbers in visible text is not attempted globally; existing deck keeps appendix labels.
prs.save(OUT)
print(OUT)
