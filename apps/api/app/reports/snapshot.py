"""Immutable STR/SAR snapshot: taken at submission, re-verified before approval and export."""
from sqlalchemy.orm import Session

from app.cases.evidence import verified_evidence_path
from app.core.errors import Conflict
from app.db.models import Account, Alert, Customer, Evidence, Transaction, TransactionRuleMatch


def _account_number(db: Session, account_id):
    account = db.get(Account, account_id) if account_id else None
    return account.account_number if account else None


def make_snapshot(db: Session, case) -> dict:
    """Bản chụp bất biến của hồ sơ lúc trình báo cáo: khách hàng, mọi cảnh báo và giao dịch
    liên quan, rule đã khớp (đúng phiên bản) và bằng chứng kèm SHA-256."""
    customer = db.get(Customer, case.customer_id)
    alerts = db.query(Alert).filter_by(case_id=case.case_id).order_by(Alert.created_at, Alert.alert_id).all()
    evidence = (db.query(Evidence).filter_by(case_id=case.case_id)
                .order_by(Evidence.uploaded_at, Evidence.evidence_id).all())
    for row in evidence:
        verified_evidence_path(row)
    alert_blocks = []
    for alert in alerts:
        tx = db.get(Transaction, alert.transaction_id)
        matches = (db.query(TransactionRuleMatch).filter_by(transaction_id=tx.transaction_id)
                   .order_by(TransactionRuleMatch.rule_code).all())
        alert_blocks.append({
            'alert_id': str(alert.alert_id), 'alert_code': alert.alert_code, 'severity': alert.severity,
            'transaction': {
                'transaction_id': str(tx.transaction_id), 'transaction_ref': tx.transaction_ref,
                'occurred_at': tx.occurred_at.isoformat(), 'amount': str(tx.amount), 'currency': tx.currency,
                'transaction_type': tx.transaction_type, 'channel': tx.channel, 'description': tx.description,
                'source_account': _account_number(db, tx.source_account_id),
                'destination_account': _account_number(db, tx.destination_account_id),
                'risk_score': str(tx.risk_score), 'risk_level': tx.risk_level,
                'customer_risk_multiplier': str(tx.customer_risk_multiplier),
                'regulatory_flags': list(tx.regulatory_flags or []),
            },
            'matches': [{'rule_code': m.rule_code, 'rule_version': m.rule_version,
                         'contribution': str(m.contribution), 'matched_signals': m.matched_signals} for m in matches],
        })
    return {
        'case_id': str(case.case_id), 'case_code': case.case_code, 'case_conclusion': case.conclusion,
        'customer': {'customer_id': str(customer.customer_id), 'customer_code': customer.customer_code,
                     'full_name': customer.full_name, 'customer_type': customer.customer_type} if customer else None,
        'alerts': alert_blocks,
        'evidence': [{'evidence_id': str(e.evidence_id), 'evidence_code': e.evidence_code, 'file_name': e.file_name,
                      'sha256': e.sha256, 'bytes': e.file_size_bytes} for e in evidence],
    }


def verify_snapshot_evidence(db: Session, snapshot: dict) -> None:
    for item in snapshot.get('evidence', []):
        row = db.get(Evidence, item['evidence_id'])
        if not row or row.sha256 != item['sha256'] or row.file_size_bytes != item['bytes']:
            raise Conflict('Metadata bằng chứng đã thay đổi so với bản trình duyệt')
        verified_evidence_path(row)


def serialize_report(report) -> dict:
    return {name: getattr(report, name) for name in (
        'report_id', 'report_code', 'case_id', 'narrative', 'status', 'is_locked', 'prepared_by', 'approved_by',
        'created_at', 'updated_at', 'submitted_at', 'approved_at', 'version', 'snapshot')}
