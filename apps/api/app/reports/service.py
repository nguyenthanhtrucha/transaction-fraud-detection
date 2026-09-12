"""STR/SAR workflow: DRAFT → SUBMITTED (immutable snapshot) → APPROVED (locked), or returned.

Only the Analyst who owns the case drafts and submits; a Compliance Officer other than
the preparer approves or returns it (maker-checker). One open report per case at a
time. Every transition locks the case row, then the report row (same order
everywhere), and checks an optimistic version so a stale screen cannot overwrite a
newer decision. An approved report is locked by a database trigger as well.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Forbidden, Invalid, NotFound
from app.db.models import Case, Customer, StrSarReport, User
from app.realtime import events
from app.reports.snapshot import make_snapshot, serialize_report, verify_snapshot_evidence


def _username(db: Session, user_id):
    user = db.get(User, user_id) if user_id else None
    return user.username if user else None


def enrich(db: Session, report: StrSarReport) -> dict:
    """serialize_report + the display fields the console list/detail needs."""
    data = serialize_report(report)
    for key in ('report_id', 'case_id', 'prepared_by', 'approved_by'):
        if data.get(key) is not None:
            data[key] = str(data[key])
    data['prepared_by_username'] = _username(db, report.prepared_by)
    data['approved_by_username'] = _username(db, report.approved_by)
    case = db.get(Case, report.case_id)
    customer = db.get(Customer, case.customer_id) if case else None
    data['case_code'] = case.case_code if case else None
    data['case_status'] = case.status if case else None
    data['case_conclusion'] = case.conclusion if case else None
    data['subject'] = customer.full_name if customer else None
    data['subject_code'] = customer.customer_code if customer else None
    return data


def _locked_report(db: Session, report_id):
    # Lock order is case -> report, shared by all report transitions.
    case_id = db.query(StrSarReport.case_id).filter_by(report_id=report_id).scalar()
    if not case_id:
        raise NotFound('Không tìm thấy báo cáo')
    case = db.get(Case, case_id, with_for_update=True)
    report = db.get(StrSarReport, report_id, with_for_update=True, populate_existing=True)
    return case, report


def _check_version(report: StrSarReport, expected: int) -> None:
    if report.version != expected:
        raise Conflict('Báo cáo đã thay đổi; tải lại phiên bản mới')


def _record(db: Session, report: StrSarReport, user: User, action: str, before: str, reason=None) -> None:
    report.version += 1
    report.updated_at = datetime.now(timezone.utc)
    write_audit(db, user_id=user.user_id, action=action, target_table='str_sar_reports',
                target_id=str(report.report_id), target_code=report.report_code, before_value={'status': before},
                after_value={'status': report.status, 'version': report.version}, reason=reason)


def _commit_and_publish(db: Session, report: StrSarReport) -> dict:
    """Mỗi bước vòng đời là một sự kiện: console cập nhật số chờ duyệt ngay sau commit."""
    db.commit()
    events.publish({'type': 'report.updated', 'report_id': str(report.report_id),
                    'case_id': str(report.case_id), 'status': report.status})
    return enrich(db, report)


def list_reports(db: Session, case_id=None, limit=50, offset=0) -> list[dict]:
    query = db.query(StrSarReport)
    if case_id:
        query = query.filter_by(case_id=case_id)
    rows = query.order_by(StrSarReport.created_at.desc(), StrSarReport.report_id).offset(offset).limit(limit)
    return [enrich(db, r) for r in rows]


def get_report(db: Session, report_id) -> dict:
    report = db.get(StrSarReport, report_id)
    if not report:
        raise NotFound('Không tìm thấy báo cáo')
    return enrich(db, report)


def create_report(db: Session, case_id, narrative: str, user: User) -> dict:
    case = db.get(Case, case_id, with_for_update=True)
    if not case:
        raise NotFound('Không tìm thấy hồ sơ')
    if case.opened_by != user.user_id:
        raise Forbidden('Chỉ Analyst phụ trách vụ việc được lập báo cáo')
    if case.status == 'OPEN':
        raise Conflict('Hồ sơ phải được đưa vào điều tra trước khi lập báo cáo')
    if case.conclusion in {'FALSE_POSITIVE', 'INCONCLUSIVE'}:
        raise Conflict('Kết luận hiện tại không đủ cơ sở lập STR/SAR')
    # Mỗi vụ việc chỉ một báo cáo đang mở; khoá hàng hồ sơ ở trên tuần tự hoá các lần tạo.
    pending = (db.query(StrSarReport.report_code)
               .filter(StrSarReport.case_id == case.case_id, StrSarReport.status != 'APPROVED').first())
    if pending:
        raise Conflict(f'Vụ việc đã có báo cáo {pending.report_code} chưa phê duyệt; hoàn tất báo cáo đó trước')
    report = StrSarReport(case_id=case.case_id, narrative=narrative, prepared_by=user.user_id, version=1)
    db.add(report)
    db.flush()
    write_audit(db, user_id=user.user_id, action='CREATE_REPORT', target_table='str_sar_reports',
                target_id=str(report.report_id), target_code=report.report_code,
                after_value={'case_code': case.case_code, 'status': report.status})
    return _commit_and_publish(db, report)


def edit_report(db: Session, report_id, expected_version: int, narrative: str, user: User) -> dict:
    case, report = _locked_report(db, report_id)
    _check_version(report, expected_version)
    if report.status != 'DRAFT' or report.is_locked:
        raise Conflict('Chỉ được sửa báo cáo nháp')
    if report.prepared_by != user.user_id:
        raise Forbidden('Chỉ người lập được sửa báo cáo')
    report.narrative = narrative
    _record(db, report, user, 'EDIT_REPORT', 'DRAFT')
    return _commit_and_publish(db, report)


def submit_report(db: Session, report_id, expected_version: int, user: User) -> dict:
    case, report = _locked_report(db, report_id)
    _check_version(report, expected_version)
    if report.status != 'DRAFT' or report.is_locked:
        raise Conflict('Chỉ được trình báo cáo nháp')
    if report.prepared_by != user.user_id:
        raise Forbidden('Chỉ người lập được trình báo cáo')
    if case.status not in {'PENDING_APPROVAL', 'CLOSED'} or case.conclusion not in {'CONFIRMED_AML', 'CONFIRMED_FRAUD'}:
        raise Conflict('Cần kết luận xác nhận AML/gian lận đã được trình duyệt')
    report.snapshot = make_snapshot(db, case)
    report.submitted_at = datetime.now(timezone.utc)
    report.status = 'SUBMITTED'
    _record(db, report, user, 'SUBMIT_REPORT', 'DRAFT')
    return _commit_and_publish(db, report)


def approve_report(db: Session, report_id, expected_version: int, user: User) -> dict:
    case, report = _locked_report(db, report_id)
    _check_version(report, expected_version)
    if report.status != 'SUBMITTED' or not report.snapshot:
        raise Conflict('Báo cáo chưa được trình duyệt')
    if report.prepared_by == user.user_id:
        raise Forbidden('Người lập không được tự duyệt báo cáo')
    if case.status != 'CLOSED' or case.approved_by is None or case.conclusion != report.snapshot['case_conclusion']:
        raise Conflict('Cần hồ sơ đã được phê duyệt với cùng kết luận')
    verify_snapshot_evidence(db, report.snapshot)
    report.status, report.is_locked = 'APPROVED', True
    report.approved_by, report.approved_at = user.user_id, datetime.now(timezone.utc)
    _record(db, report, user, 'APPROVE_REPORT', 'SUBMITTED')
    return _commit_and_publish(db, report)


def return_report(db: Session, report_id, expected_version: int, reason: str | None, user: User) -> dict:
    case, report = _locked_report(db, report_id)
    _check_version(report, expected_version)
    if report.status != 'SUBMITTED':
        raise Conflict('Chỉ được trả lại báo cáo đang chờ duyệt')
    if report.prepared_by == user.user_id:
        raise Forbidden('Người lập không được tự xử lý phê duyệt')
    if not reason or len(reason.strip()) < 5:
        raise Invalid('Cần lý do trả lại tối thiểu 5 ký tự')
    report.status, report.snapshot, report.submitted_at = 'DRAFT', None, None
    _record(db, report, user, 'RETURN_REPORT', 'SUBMITTED', reason)
    return _commit_and_publish(db, report)


def export_pdf(db: Session, report_id, user: User) -> tuple[bytes, str]:
    """PDF từ bản chụp lúc trình (không tính lại điểm); kiểm lại hash bằng chứng trước khi xuất."""
    case, report = _locked_report(db, report_id)
    if not report.snapshot:
        raise Conflict('Cần trình báo cáo để tạo bản chụp dữ liệu trước khi xuất PDF')
    verify_snapshot_evidence(db, report.snapshot)
    from app.reports.pdf import render_report_pdf  # reportlab + font load only when exporting
    data = render_report_pdf(report, case_code=case.case_code, preparer=_username(db, report.prepared_by),
                             approver=_username(db, report.approved_by))
    write_audit(db, user_id=user.user_id, action='EXPORT_REPORT_PDF', target_table='str_sar_reports',
                target_id=str(report_id), target_code=report.report_code,
                after_value={'status': report.status, 'version': report.version})
    db.commit()
    return data, report.report_code
