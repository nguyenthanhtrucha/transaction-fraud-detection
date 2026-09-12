"""Render the submitted snapshot; never recalculate historical scores for export."""
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape
import json
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

FONT = 'TMFDSans'
pdfmetrics.registerFont(TTFont(FONT, str(Path(__file__).with_name('assets')/'DejaVuSans.ttf')))
BODY = ParagraphStyle('Body', fontName=FONT, fontSize=9, leading=14, spaceAfter=8, splitLongWords=True)
TITLE = ParagraphStyle('Title', parent=BODY, fontSize=23, leading=28, textColor=colors.HexColor('#153a59'), spaceAfter=14)
HEADING = ParagraphStyle('Heading', parent=BODY, fontSize=12, leading=18, textColor=colors.HexColor('#153a59'), spaceBefore=12, spaceAfter=8)
SMALL = ParagraphStyle('Small', parent=BODY, fontSize=7, leading=11)

TX_LABELS = {'transaction_ref': 'Mã giao dịch', 'occurred_at': 'Thời điểm', 'amount': 'Số tiền',
             'currency': 'Tiền tệ', 'transaction_type': 'Loại giao dịch', 'channel': 'Kênh',
             'description': 'Nội dung', 'source_account': 'Tài khoản nguồn',
             'destination_account': 'Tài khoản đích', 'risk_score': 'Điểm rủi ro',
             'risk_level': 'Mức rủi ro', 'customer_risk_multiplier': 'Hệ số khách hàng'}


def paragraph(value, style=BODY):
    return Paragraph(escape(str(value)).replace('\n', '<br/>'), style)


def render_report_pdf(report, case_code=None, preparer=None, approver=None):
    snapshot = report.snapshot
    stream = BytesIO()
    doc = SimpleDocTemplate(stream, pagesize=A4, rightMargin=42, leftMargin=42,
                            topMargin=44, bottomMargin=48, title=f'STR/SAR {report.report_code}')
    status = 'ĐÃ PHÊ DUYỆT' if report.status == 'APPROVED' else 'CHƯA PHÊ DUYỆT'
    story = [paragraph('Transaction Monitoring & Fraud Detection | STR / SAR', TITLE),
             paragraph(f'BÁO CÁO GIAO DỊCH ĐÁNG NGỜ · {status}', HEADING),
             paragraph('Lập từ bản chụp dữ liệu tại thời điểm trình duyệt; số liệu không được tính lại sau khi trình.', SMALL)]
    metadata = [('Mã báo cáo', report.report_code), ('Phiên bản / trạng thái', f'{report.version} / {report.status}'),
                ('Hồ sơ', case_code or snapshot.get('case_code') or report.case_id),
                ('Người lập', preparer or report.prepared_by),
                ('Người duyệt', approver or report.approved_by or 'Chưa có'), ('Trình duyệt', report.submitted_at),
                ('Phê duyệt', report.approved_at or 'Chưa có')]
    table = Table([[paragraph(k, SMALL), paragraph(v, SMALL)] for k, v in metadata], colWidths=[110, 401])
    table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BACKGROUND',(0,0),(-1,-1),colors.HexColor('#f1f5f9')),
        ('LEFTPADDING',(0,0),(-1,-1),8), ('RIGHTPADDING',(0,0),(-1,-1),8),
        ('TOPPADDING',(0,0),(-1,-1),4), ('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    story += [table, paragraph('1. Hồ sơ và giao dịch', HEADING)]
    customer = snapshot.get('customer')
    if customer:
        story.append(paragraph(f"Khách hàng: {customer['full_name']} ({customer['customer_code']})"))
    story.append(paragraph(f"Kết luận khi trình duyệt: {snapshot['case_conclusion']}"))
    for block in snapshot.get('alerts', []):
        story.append(paragraph(f"Cảnh báo {block['alert_code']} · mức {block['severity']}", HEADING))
        tx = block['transaction']
        for key, label in TX_LABELS.items():
            story.append(paragraph(f'{label}: {tx.get(key) or "Không có dữ liệu"}'))
    story.append(paragraph('2. Nội dung điều tra', HEADING))
    for line in report.narrative.splitlines():
        story.append(paragraph(line) if line else Spacer(1, 6))
    story.append(paragraph('3. Bằng chứng rule tại thời điểm đánh giá', HEADING))
    for block in snapshot.get('alerts', []):
        for match in block['matches']:
            story.append(paragraph(f"{block['alert_code']} · {match['rule_code']} · phiên bản {match['rule_version']} · đóng góp {match['contribution']}"))
            story.append(paragraph(json.dumps(match['matched_signals'], ensure_ascii=False, indent=2), SMALL))
    story.append(paragraph('4. Tệp bằng chứng và SHA-256', HEADING))
    if not snapshot['evidence']:
        story.append(paragraph('Không có tệp bằng chứng đính kèm.'))
    for item in snapshot['evidence']:
        story.append(paragraph(f"{item.get('evidence_code', '')} {item['file_name']} ({item['bytes']} bytes)"))
        story.append(paragraph(f"SHA-256: {item['sha256']}", SMALL))

    def footer(canvas, document):
        canvas.setFont(FONT, 7)
        canvas.setFillColor(colors.HexColor('#64748b'))
        canvas.drawString(42, 26, f'TMFD | {report.report_code} | {report.status}')
        canvas.drawRightString(A4[0]-42, 26, f'Trang {document.page}')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return stream.getvalue()
