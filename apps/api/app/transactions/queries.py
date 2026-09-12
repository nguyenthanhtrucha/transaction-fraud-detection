"""Read models for transactions, shared by the alert and case screens.

Presentation-safe shapes only (business codes, account numbers, customer names);
no scoring or workflow decision happens here.
"""
from datetime import timedelta
from uuid import UUID

from sqlalchemy import or_, text
from sqlalchemy.orm import Session, aliased

from app.core.errors import Invalid, NotFound
from app.core.read_helpers import corridor, since_for_window
from app.db.models import (
    Account, Alert, Customer, CustomerDevice, Device, Province, Rule, Transaction, TransactionRuleMatch,
)

TX_STATUS = ("PENDING", "PROCESSING", "APPROVED", "FLAGGED")


def _num(value):
    return float(value) if value is not None else None


def transaction_row(tx, src_acc, dst_acc, src_cus, dst_cus) -> dict:
    primary_cus = src_cus or dst_cus
    counterparty_cus = dst_cus if src_cus else None
    src_country = src_cus.country_code if src_cus else None
    dst_country = dst_cus.country_code if dst_cus else (tx.ip_country_code or None)
    return {
        "transaction_id": str(tx.transaction_id),
        "transaction_ref": tx.transaction_ref,
        "occurred_at": tx.occurred_at,
        "amount": str(tx.amount),
        "currency": tx.currency,
        "transaction_type": tx.transaction_type,
        "channel": tx.channel,
        "description": tx.description,
        "status": tx.status,
        "risk_score": _num(tx.risk_score),
        "risk_level": tx.risk_level,
        "regulatory_flags": list(tx.regulatory_flags or []),
        "customer_name": primary_cus.full_name if primary_cus else None,
        "customer_code": primary_cus.customer_code if primary_cus else None,
        "counterparty_name": counterparty_cus.full_name if counterparty_cus else None,
        "source_account": src_acc.account_number if src_acc else None,
        "destination_account": dst_acc.account_number if dst_acc else None,
        "corridor": corridor(src_country, dst_country),
        "ip_country_code": tx.ip_country_code,
    }


def joined_transactions(db: Session):
    SrcAcc, DstAcc = aliased(Account), aliased(Account)
    SrcCus, DstCus = aliased(Customer), aliased(Customer)
    query = (
        db.query(Transaction, SrcAcc, DstAcc, SrcCus, DstCus)
        .outerjoin(SrcAcc, Transaction.source_account_id == SrcAcc.account_id)
        .outerjoin(DstAcc, Transaction.destination_account_id == DstAcc.account_id)
        .outerjoin(SrcCus, SrcAcc.customer_id == SrcCus.customer_id)
        .outerjoin(DstCus, DstAcc.customer_id == DstCus.customer_id)
    )
    return query, SrcAcc, DstAcc, SrcCus, DstCus


def feed_row(db: Session, transaction_id: UUID) -> dict:
    """The same presentation-safe shape as the console list, read after commit so a
    realtime event never describes a row that is not durable in PostgreSQL."""
    row = joined_transactions(db)[0].filter(Transaction.transaction_id == transaction_id).first()
    return transaction_row(*row) if row else {"transaction_id": str(transaction_id)}


def search_filter(term: str, *, codes=(), accounts=(), customers=(), names=()):
    """Tìm theo mã nghiệp vụ / số tài khoản (khớp đúng, dùng chỉ mục UNIQUE) hoặc tên
    khách hàng (chứa chuỗi, chỉ mục trigram). Không quét chuỗi con trên mã/UUID."""
    term = term.strip()
    upper = term.upper()
    conditions = [col.ilike(f"%{term}%") for col in names]
    conditions += [col == upper for col in codes]
    conditions += [col == upper for col in customers]
    if term.isdigit():
        conditions += [col == term for col in accounts]
    return or_(*conditions) if conditions else None


def list_transactions(db: Session, *, q=None, status=None, window=None, flagged=None, min_score=None,
                      regulatory=None, limit=25, offset=0) -> dict:
    """Server-side search / filter / sort / paginate for the transaction lookup screen."""
    query, SrcAcc, DstAcc, SrcCus, DstCus = joined_transactions(db)
    if status:
        if status not in TX_STATUS:
            raise Invalid("Trạng thái giao dịch không hợp lệ")
        query = query.filter(Transaction.status == status)
    if flagged is True:
        query = query.filter(Transaction.status == "FLAGGED")
    if flagged is False:
        query = query.filter(Transaction.status != "FLAGGED")
    if regulatory is True:
        query = query.filter(Transaction.regulatory_flags != text("'{}'"))
    since = since_for_window(window)
    if since is not None:
        query = query.filter(Transaction.occurred_at >= since)
    if min_score is not None:
        query = query.filter(Transaction.risk_score >= min_score)
    if q and q.strip():
        query = query.filter(search_filter(
            q, codes=[Transaction.transaction_ref], accounts=[SrcAcc.account_number, DstAcc.account_number],
            customers=[SrcCus.customer_code, DstCus.customer_code], names=[SrcCus.full_name, DstCus.full_name]))
    total = query.order_by(None).count()
    rows = (query.order_by(Transaction.occurred_at.desc(), Transaction.transaction_id)
            .offset(offset).limit(limit).all())
    return {"items": [transaction_row(*r) for r in rows], "total": total, "limit": limit, "offset": offset}


def matched_rules_for(db: Session, transaction_id) -> list[dict]:
    rows = (
        db.query(TransactionRuleMatch, Rule.rule_name)
        .outerjoin(Rule, TransactionRuleMatch.rule_code == Rule.rule_code)
        .filter(TransactionRuleMatch.transaction_id == transaction_id)
        .order_by(TransactionRuleMatch.rule_code)
        .all()
    )
    return [{
        "rule_code": m.rule_code,
        "rule_name": rule_name,
        "rule_version": m.rule_version,
        "contribution": _num(m.contribution),
        "matched_signals": m.matched_signals,
    } for m, rule_name in rows]


def customer_block(db: Session, cus: Customer | None) -> dict | None:
    if cus is None:
        return None
    province = db.get(Province, cus.province_code) if cus.province_code else None
    return {
        "customer_id": str(cus.customer_id),
        "customer_code": cus.customer_code,
        "full_name": cus.full_name,
        "customer_type": cus.customer_type,
        "occupation": cus.occupation,
        "province_code": cus.province_code,
        "province_name": province.name if province else None,
        "country_code": cus.country_code,
        "risk_level": cus.risk_level,
        "kyc_verified": cus.kyc_verified,
        "onboarded_at": cus.onboarded_at,
    }


def transaction_detail(db: Session, transaction_id: UUID) -> dict:
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise NotFound("Không tìm thấy giao dịch")

    def account_block(account_id):
        acc = db.get(Account, account_id) if account_id else None
        if not acc:
            return None
        return {
            "account_id": str(acc.account_id),
            "account_number": acc.account_number,
            "account_type": acc.account_type,
            "currency": acc.currency,
            "status": acc.status,
            "opened_at": acc.opened_at,
            "customer": customer_block(db, db.get(Customer, acc.customer_id)),
        }

    source = account_block(tx.source_account_id)
    destination = account_block(tx.destination_account_id)
    primary = source or destination
    customer = primary["customer"] if primary else None

    device = None
    if tx.device_id:
        dev = db.get(Device, tx.device_id)
        binding = db.get(CustomerDevice, (UUID(customer["customer_id"]), tx.device_id)) if customer else None
        device = {
            "device_type": dev.device_type,
            "os_name": dev.os_name,
            "fingerprint_prefix": dev.device_fingerprint[:12],
            "customer_first_seen_at": binding.first_seen_at if binding else None,
        }

    alert = db.query(Alert).filter(Alert.transaction_id == tx.transaction_id).first()
    matched = matched_rules_for(db, tx.transaction_id)

    note = None
    if tx.status == "APPROVED":
        note = "Điểm rủi ro dưới ngưỡng — giao dịch được chấp thuận, không tạo cảnh báo."
    elif tx.status in ("PENDING", "PROCESSING"):
        note = "Giao dịch đang chờ đánh giá quy tắc."

    account_ids = [i for i in (tx.source_account_id, tx.destination_account_id) if i]
    related_rows, related_alerts = [], []
    if account_ids:
        lo = tx.occurred_at - timedelta(hours=48)
        hi = tx.occurred_at + timedelta(hours=48)
        related = (
            joined_transactions(db)[0].filter(
                Transaction.transaction_id != tx.transaction_id,
                Transaction.occurred_at >= lo, Transaction.occurred_at <= hi,
                or_(Transaction.source_account_id.in_(account_ids),
                    Transaction.destination_account_id.in_(account_ids)),
            )
            .order_by(Transaction.occurred_at.desc(), Transaction.transaction_id)
            .limit(25).all()
        )
        related_rows = [transaction_row(*r) for r in related]
        related_ids = [UUID(r["transaction_id"]) for r in related_rows] + [tx.transaction_id]
        alert_rows = (db.query(Alert).filter(Alert.transaction_id.in_(related_ids))
                      .order_by(Alert.created_at.desc()).limit(10).all())
        related_alerts = [{
            "alert_id": str(a.alert_id), "alert_code": a.alert_code, "transaction_id": str(a.transaction_id),
            "severity": a.severity, "status": a.status, "created_at": a.created_at,
        } for a in alert_rows]

    return {
        "transaction_id": str(tx.transaction_id),
        "transaction_ref": tx.transaction_ref,
        "idempotency_key": tx.idempotency_key,
        "occurred_at": tx.occurred_at,
        "received_at": tx.received_at,
        "scored_at": tx.scored_at,
        "amount": str(tx.amount),
        "currency": tx.currency,
        "transaction_type": tx.transaction_type,
        "channel": tx.channel,
        "description": tx.description,
        "status": tx.status,
        "risk_score": _num(tx.risk_score),
        "risk_level": tx.risk_level,
        "customer_risk_multiplier": _num(tx.customer_risk_multiplier),
        "regulatory_flags": list(tx.regulatory_flags or []),
        "device": device,
        "ip_address": str(tx.ip_address) if tx.ip_address else None,
        "ip_country_code": tx.ip_country_code,
        "corridor": corridor(
            customer["country_code"] if customer else None,
            (destination["customer"]["country_code"] if destination and destination["customer"] else None)
            or tx.ip_country_code,
        ),
        "source": source,
        "destination": destination,
        "customer": customer,
        "counterparty": (destination["customer"] if source and destination else None),
        "rule_evaluation": {
            "alert_id": str(alert.alert_id) if alert else None,
            "alert_code": alert.alert_code if alert else None,
            "alert_status": alert.status if alert else None,
            "risk_score": _num(tx.risk_score),
            "risk_level": tx.risk_level,
            "customer_risk_multiplier": _num(tx.customer_risk_multiplier),
            "scoring_config": tx.scoring_config,
            "matched_rules": matched,
            "note": note,
        },
        "related_transactions": related_rows,
        "related_alerts": related_alerts,
    }
