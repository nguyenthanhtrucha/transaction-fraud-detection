"""Back-dated analyst / compliance activity on the generated alerts (DEMO data).

Follows the same lifecycle rules as the API (state machine, maker-checker,
immutable snapshot + SHA-256 evidence) but writes explicit historical timestamps,
so the demo database shows a realistic operation instead of 30 days of untouched
alerts: old false positives dismissed with reasons, cases at every stage, one
approved and one submitted STR report, and a fresh OPEN queue for the live demo.
"""
import csv
import hashlib
import io
import random
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select

from app.core.ids import uuid7
from app.db.models import (
    Account, Alert, Case, CaseActivity, Customer, Evidence, StrSarReport, Transaction, TransactionRuleMatch, User,
)
from app.audit.service import write_audit
from app.cases.evidence import evidence_root
from app.reports.snapshot import make_snapshot
from app.core.lifecycle import transition

VN = ZoneInfo('Asia/Ho_Chi_Minh')
H = timedelta(hours=1)
M = timedelta(minutes=1)

# Lý do đóng cảnh báo sai theo rule chính (nghiệp vụ, tiếng Việt).
DISMISS_REASONS = {
    'TM-01': 'Khách hàng xuất trình hợp đồng mua bán; các khoản chuyển theo tiến độ thanh toán đã thoả thuận.',
    'TM-02': 'Khách hàng nhận tiền thưởng rồi chuyển cho bố mẹ; đã xác minh qua cuộc gọi tới số điện thoại đăng ký và chứng từ trả thưởng.',
    'TM-03': 'Tài khoản nhận tiền góp quỹ nhóm/lớp rồi thanh toán chi phí chung; số tiền nhỏ, người gửi là người quen.',
    'TM-04': 'Nhóm bạn chia tiền chi tiêu chung và hoàn trả lẫn nhau; không có dấu hiệu tạo doanh thu giả.',
    'TM-05': 'Khách hàng xác nhận khoản chi lớn của chính chủ (học phí/mua sắm); phù hợp thu nhập đã kê khai.',
    'TM-06': 'Đối tác đã được gỡ khỏi diện nghi vấn sau khi cơ quan chức năng xác minh.',
    'TM-07': 'Tài khoản mới của hộ kinh doanh, dòng tiền phù hợp hoạt động bán hàng đã đăng ký.',
    'FRD-01': 'Khách hàng thanh toán nhiều đơn hàng liên tiếp tại siêu thị; đã xác nhận qua ứng dụng.',
    'FRD-02': 'Khách hàng đổi điện thoại mới và đã xác thực sinh trắc học theo Quyết định 2345/QĐ-NHNN.',
    'FRD-03': 'Khách hàng đang công tác ngoài tỉnh, truy cập qua mạng mới; đã xác nhận giao dịch chính chủ.',
    'FRD-04': 'Khách hàng xác nhận đổi thiết bị và tự thực hiện giao dịch; không có yêu cầu hỗ trợ bất thường.',
    'FRD-05': 'Vợ chồng dùng chung máy tính bảng tại nhà; quan hệ gia đình khớp hồ sơ KYC.',
}
DEFAULT_REASON = 'Đã rà soát lịch sử giao dịch và liên hệ khách hàng; giao dịch phù hợp hồ sơ, không có dấu hiệu gian lận.'


class Workflow:
    def __init__(self, db, now: datetime, rng: random.Random):
        self.db, self.now, self.rng = db, now, rng
        users = db.scalars(select(User).where(User.is_active.is_(True))).all()
        self.analysts = [u for u in users if u.role == 'ANALYST']
        self.compliance = [u for u in users if u.role == 'COMPLIANCE_OFFICER']
        if not self.analysts or not self.compliance:
            raise RuntimeError('Cần seed nhân sự demo (Analyst, Compliance Officer) trước')

    def cap(self, moment: datetime) -> datetime:
        return min(moment, self.now - M)

    # ------------------------------------------------------------------ primitives
    def audit(self, user, action, table, target_id, code, before=None, after=None, reason=None, at=None):
        write_audit(self.db, user_id=user.user_id, action=action, target_table=table, target_id=str(target_id),
                    target_code=code, before_value=before, after_value=after, reason=reason, created_at=at)

    def activity(self, case, user, kind, content, at):
        self.db.add(CaseActivity(case_id=case.case_id, actor_id=user.user_id, activity_type=kind,
                                 content=content, created_at=at))

    def claim(self, alert, user, at, reason=None):
        before = {'status': alert.status}
        transition('alert', alert, 'IN_REVIEW')
        alert.assigned_to, alert.updated_at = user.user_id, at
        self.audit(user, 'ACKNOWLEDGE_ALERT', 'alerts', alert.alert_id, alert.alert_code, before,
                   {'status': alert.status}, reason, at)

    def dismiss(self, alert, user, reason, at):
        before = {'status': alert.status}
        transition('alert', alert, 'DISMISSED')
        alert.dismiss_reason, alert.resolved_at, alert.updated_at = reason, at, at
        self.audit(user, 'DISMISS_ALERT', 'alerts', alert.alert_id, alert.alert_code, before,
                   {'status': alert.status}, reason, at)

    def open_case(self, alert, user, customer_id, at) -> Case:
        if alert.status == 'OPEN':
            self.claim(alert, user, at - 15 * M, 'Tự động nhận khi mở vụ việc')
        case = Case(customer_id=customer_id, opened_by=user.user_id, status='OPEN', opened_at=at, updated_at=at)
        self.db.add(case)
        self.db.flush()
        self.activity(case, user, 'STATUS_CHANGE', f'Mở hồ sơ điều tra từ cảnh báo {alert.alert_code}', at)
        transition('alert', alert, 'ESCALATED')
        alert.case_id, alert.updated_at = case.case_id, at
        self.audit(user, 'OPEN_CASE', 'cases', case.case_id, case.case_code,
                   after={'alert_code': alert.alert_code}, at=at)
        return case

    def link(self, alert, case, user, at):
        if alert.status == 'OPEN':
            self.claim(alert, user, at - 5 * M)
        transition('alert', alert, 'ESCALATED')
        alert.case_id, alert.updated_at = case.case_id, at
        self.activity(case, user, 'NOTE', f'Gộp cảnh báo {alert.alert_code} vào hồ sơ vì cùng khách hàng và cùng chuỗi giao dịch', at)
        self.audit(user, 'LINK_ALERT_CASE', 'alerts', alert.alert_id, alert.alert_code,
                   after={'case_code': case.case_code}, at=at)

    def case_status(self, case, user, status, at, conclusion=None):
        before = {'status': case.status, 'conclusion': case.conclusion}
        if status == 'PENDING_APPROVAL':
            case.conclusion = conclusion
        if status == 'CLOSED':
            case.approved_by, case.closed_at = user.user_id, at
            for alert in self.db.scalars(select(Alert).where(Alert.case_id == case.case_id)).all():
                if alert.status == 'ESCALATED':
                    transition('alert', alert, 'CLOSED')
                    alert.resolved_at, alert.updated_at = at, at
        transition('case', case, status)
        case.updated_at = at
        self.activity(case, user, 'STATUS_CHANGE', f"{before['status']} → {status}", at)
        self.audit(user, 'TRANSITION_CASE', 'cases', case.case_id, case.case_code, before,
                   {'status': case.status, 'conclusion': case.conclusion}, at=at)
        self.db.flush()

    def evidence(self, case, user, file_name, content: bytes, at):
        evidence_id = uuid7(int(at.timestamp() * 1000))
        path = evidence_root() / f'{evidence_id}.bin'
        path.write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        row = Evidence(evidence_id=evidence_id, case_id=case.case_id, uploaded_by=user.user_id, file_name=file_name,
                       storage_path=path.name, sha256=digest, file_size_bytes=len(content), uploaded_at=at)
        self.db.add(row)
        self.db.flush()
        self.activity(case, user, 'EVIDENCE_ATTACHED', f'{row.evidence_code} · {file_name}; SHA-256={digest}', at)
        self.audit(user, 'UPLOAD_EVIDENCE', 'evidence', evidence_id, row.evidence_code,
                   after={'case_code': case.case_code, 'sha256': digest, 'bytes': len(content)}, at=at)

    def report(self, case, user, narrative, at) -> StrSarReport:
        report = StrSarReport(case_id=case.case_id, narrative=narrative, prepared_by=user.user_id, version=1,
                              created_at=at, updated_at=at)
        self.db.add(report)
        self.db.flush()
        self.audit(user, 'CREATE_REPORT', 'str_sar_reports', report.report_id, report.report_code,
                   after={'case_code': case.case_code, 'status': 'DRAFT'}, at=at)
        return report

    def submit(self, report, case, user, at):
        self.db.flush()
        report.snapshot = make_snapshot(self.db, case)
        report.submitted_at, report.status = at, 'SUBMITTED'
        report.version += 1
        report.updated_at = at
        self.audit(user, 'SUBMIT_REPORT', 'str_sar_reports', report.report_id, report.report_code,
                   {'status': 'DRAFT'}, {'status': 'SUBMITTED', 'version': report.version}, at=at)
        # Mỗi bước vòng đời phải là một UPDATE riêng: trigger fn_str_report_guard kiểm tra từng chuyển trạng thái.
        self.db.flush()

    def approve(self, report, user, at):
        report.status, report.is_locked = 'APPROVED', True
        report.approved_by, report.approved_at = user.user_id, at
        report.version += 1
        report.updated_at = at
        self.audit(user, 'APPROVE_REPORT', 'str_sar_reports', report.report_id, report.report_code,
                   {'status': 'SUBMITTED'}, {'status': 'APPROVED', 'version': report.version}, at=at)
        self.db.flush()

    # ------------------------------------------------------------------ documents
    def statement_csv(self, customer_id, start, end) -> bytes:
        account_ids = select(Account.account_id).where(Account.customer_id == customer_id)
        rows = self.db.execute(
            select(Transaction).where(
                or_(Transaction.source_account_id.in_(account_ids), Transaction.destination_account_id.in_(account_ids)),
                Transaction.occurred_at >= start, Transaction.occurred_at <= end)
            .order_by(Transaction.occurred_at)).scalars().all()
        numbers = dict(self.db.execute(select(Account.account_id, Account.account_number)).all())
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(['Mã giao dịch', 'Thời điểm (giờ Việt Nam)', 'Loại', 'Kênh', 'Số tiền (VND)',
                         'Tài khoản nguồn', 'Tài khoản nhận', 'Nội dung'])
        for tx in rows:
            writer.writerow([tx.transaction_ref, tx.occurred_at.astimezone(VN).strftime('%d/%m/%Y %H:%M:%S'),
                             tx.transaction_type, tx.channel, f'{int(tx.amount):,}'.replace(',', '.'),
                             numbers.get(tx.source_account_id, ''), numbers.get(tx.destination_account_id, ''),
                             tx.description or ''])
        return buffer.getvalue().encode('utf-8-sig')


def _customer_of(db, tx) -> Customer:
    account = db.get(Account, tx.source_account_id or tx.destination_account_id)
    return db.get(Customer, account.customer_id)


def _primary_rule(db, transaction_id) -> str | None:
    row = db.execute(select(TransactionRuleMatch.rule_code).where(TransactionRuleMatch.transaction_id == transaction_id)
                     .order_by(TransactionRuleMatch.contribution.desc())).first()
    return row[0] if row else None


def _narrative(scenario, customer, case, alerts, total) -> str:
    codes = ', '.join(a.alert_code for a in alerts)
    return (
        f'Đối tượng báo cáo: {customer.full_name} (mã khách hàng {customer.customer_code}).\n'
        f'Hồ sơ {case.case_code} được mở từ các cảnh báo {codes} của hệ thống giám sát giao dịch và phát hiện gian lận.\n\n'
        f'Diễn biến: {scenario.title.lower()}. Tổng giá trị các giao dịch liên quan khoảng '
        f'{int(total):,} đồng.\n'.replace(',', '.') +
        'Kết quả xác minh: đã đối chiếu sao kê, lịch sử thiết bị/IP và làm việc với khách hàng qua kênh đã đăng ký; '
        'khách hàng không giải trình được mục đích kinh tế của dòng tiền.\n\n'
        'Đề xuất: báo cáo giao dịch đáng ngờ theo Luật Phòng, chống rửa tiền 2022 và tiếp tục giám sát tăng cường '
        'đối với các tài khoản liên quan.'
    )


def run(db, ds, tx_ids, now: datetime, seed: int) -> dict:
    wf = Workflow(db, now, random.Random(seed))
    rng = wf.rng
    alerts = db.scalars(select(Alert).order_by(Alert.created_at)).all()
    by_tx = {a.transaction_id: a for a in alerts}
    handled = set()
    stats = {'cases': 0, 'reports': 0, 'dismissed': 0, 'in_review': 0}

    for scenario in ds.scenarios:
        if not scenario.outcome:
            continue
        labelled = next(t for t in scenario.transactions if t.label)
        key_alert = by_tx.get(tx_ids[labelled.idempotency_key])
        if key_alert is None:
            continue
        analyst = rng.choice(wf.analysts)
        officer = rng.choice(wf.compliance)
        t0 = key_alert.created_at
        handled.add(key_alert.alert_id)
        if scenario.outcome == 'DISMISSED':
            wf.claim(key_alert, analyst, wf.cap(t0 + 2 * H))
            wf.dismiss(key_alert, analyst, DISMISS_REASONS['FRD-05'], wf.cap(t0 + 2 * H + 25 * M))
            stats['dismissed'] += 1
            continue
        if scenario.outcome == 'IN_REVIEW':
            wf.claim(key_alert, analyst, wf.cap(t0 + 50 * M))
            stats['in_review'] += 1
            continue

        tx = db.get(Transaction, key_alert.transaction_id)
        customer = _customer_of(db, tx)
        case = wf.open_case(key_alert, analyst, customer.customer_id, wf.cap(t0 + 1 * H))
        stats['cases'] += 1
        scenario_tx = {tx_ids[t.idempotency_key] for t in scenario.transactions}
        related = [a for a in alerts if a.transaction_id in scenario_tx and a.alert_id != key_alert.alert_id
                   and a.status == 'OPEN' and _customer_of(db, db.get(Transaction, a.transaction_id)).customer_id
                   == customer.customer_id]
        for extra in related:
            wf.link(extra, case, analyst, wf.cap(max(extra.created_at, t0) + 70 * M))
            handled.add(extra.alert_id)
        wf.case_status(case, analyst, 'INVESTIGATING', wf.cap(t0 + 2 * H))
        wf.activity(case, analyst, 'NOTE', 'Đã gọi khách hàng qua số điện thoại đăng ký; khách hàng không giải trình '
                    'được nguồn gốc các khoản tiền nhận vào.', wf.cap(t0 + 4 * H))
        if scenario.outcome == 'INVESTIGATING':
            continue
        window = (t0 - timedelta(days=3), t0 + 3 * H)
        wf.evidence(case, analyst, f'sao-ke-{customer.customer_code}.csv',
                    wf.statement_csv(customer.customer_id, *window), wf.cap(t0 + 6 * H))
        memo = (f'BIÊN BẢN XÁC MINH — {case.case_code}\nKhách hàng: {customer.full_name} ({customer.customer_code})\n'
                f'Nội dung: {scenario.title}.\nNgười lập: {analyst.full_name}\n').encode('utf-8')
        wf.evidence(case, analyst, f'bien-ban-xac-minh-{case.case_code}.txt', memo, wf.cap(t0 + 7 * H))
        conclusion = 'CONFIRMED_AML' if scenario.outcome == 'CONFIRMED_AML' else 'CONFIRMED_FRAUD'
        wf.case_status(case, analyst, 'PENDING_APPROVAL', wf.cap(t0 + 20 * H), conclusion)
        if scenario.outcome == 'PENDING_APPROVAL':
            continue
        linked = db.scalars(select(Alert).where(Alert.case_id == case.case_id)).all()
        total = sum(db.get(Transaction, a.transaction_id).amount for a in linked)
        report = wf.report(case, analyst, _narrative(scenario, customer, case, linked, total), wf.cap(t0 + 22 * H))
        wf.submit(report, case, analyst, wf.cap(t0 + 26 * H))
        wf.case_status(case, officer, 'CLOSED', wf.cap(t0 + 34 * H))
        stats['reports'] += 1
        if scenario.outcome == 'CONFIRMED_AML':
            wf.approve(report, officer, wf.cap(t0 + 40 * H))

    # Cảnh báo nền: cũ → đã xử lý (phần lớn là cảnh báo sai); mới → hàng đợi.
    for alert in alerts:
        if alert.alert_id in handled or alert.status != 'OPEN':
            continue
        age = now - alert.created_at
        analyst = rng.choice(wf.analysts)
        if age > 36 * H:
            claim_at = wf.cap(alert.created_at + timedelta(minutes=rng.randint(30, 600)))
            wf.claim(alert, analyst, claim_at)
            if rng.random() < 0.12 and age < timedelta(days=4):
                stats['in_review'] += 1
                continue
            reason = DISMISS_REASONS.get(_primary_rule(db, alert.transaction_id), DEFAULT_REASON)
            wf.dismiss(alert, analyst, reason, wf.cap(claim_at + timedelta(minutes=rng.randint(10, 120))))
            stats['dismissed'] += 1
        elif age > 4 * H and rng.random() < 0.25:
            wf.claim(alert, analyst, wf.cap(alert.created_at + timedelta(minutes=rng.randint(20, 180))))
            stats['in_review'] += 1
    db.flush()
    return stats
