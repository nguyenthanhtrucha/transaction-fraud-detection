"""Watchlist of customers, accounts, devices, IPs and countries under monitoring.

entity_value is always the readable business key (account number, customer code,
device fingerprint, IP, ISO country code) so the rule engine and people see the same
value. Deactivation is a soft delete so historical alert evidence stays explainable;
only one active entry per entity (partial unique index).
"""
import ipaddress
from datetime import datetime, timezone

from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.audit.service import write_audit
from app.core.errors import Conflict, Invalid, NotFound
from app.core.ids import FINGERPRINT_RE
from app.db.models import Account, Customer, Device, User, Watchlist
from app.watchlist.schemas import WatchlistCreate, WatchlistUpdate


def _iso(value):
    return value.isoformat() if value is not None else None


def public_entry(row: Watchlist) -> dict:
    return {
        "watchlist_id": str(row.watchlist_id),
        "watchlist_code": row.watchlist_code,
        "entity_type": row.entity_type,
        "entity_value": row.entity_value,
        "source": row.source,
        "reason": row.reason,
        "added_by": str(row.added_by) if row.added_by else None,
        "is_active": row.is_active,
        "effective_from": _iso(row.effective_from),
        "created_at": _iso(row.created_at),
        "expires_at": _iso(row.expires_at),
    }


def normalize_entity(db: Session, entity_type: str, value: str) -> str:
    """Chuẩn hoá và kiểm tra thực thể tồn tại trước khi đưa vào danh sách theo dõi."""
    value = value.strip()
    if entity_type == "COUNTRY":
        value = value.upper()
        if len(value) != 2 or not value.isalpha():
            raise Invalid("Quốc gia phải là mã ISO 3166-1 alpha-2 (vd. KP, IR, MM)")
    elif entity_type == "IP":
        try:
            value = str(ipaddress.ip_address(value))
        except ValueError:
            raise Invalid("Địa chỉ IP không hợp lệ") from None
    elif entity_type == "ACCOUNT":
        if db.scalar(select(Account.account_id).where(Account.account_number == value)) is None:
            raise Invalid("Không tìm thấy số tài khoản")
    elif entity_type == "CUSTOMER":
        value = value.upper()
        if db.scalar(select(Customer.customer_id).where(Customer.customer_code == value)) is None:
            raise Invalid("Không tìm thấy mã khách hàng")
    elif entity_type == "DEVICE":
        value = value.lower()
        if not FINGERPRINT_RE.match(value) or db.scalar(
                select(Device.device_id).where(Device.device_fingerprint == value)) is None:
            raise Invalid("Không tìm thấy thiết bị (fingerprint SHA-256)")
    return value


def list_entries(db: Session, *, entity_type=None, is_active=None, q=None, limit=100, offset=0) -> list[dict]:
    query = db.query(Watchlist)
    if entity_type:
        query = query.filter(Watchlist.entity_type == entity_type)
    if is_active is not None:
        query = query.filter(Watchlist.is_active.is_(is_active))
    if q and q.strip():
        term = q.strip()
        query = query.filter(or_(Watchlist.entity_value.ilike(f"%{term}%"),
                                 Watchlist.watchlist_code == term.upper(),
                                 Watchlist.reason.ilike(f"%{term}%")))
    rows = query.order_by(Watchlist.created_at.desc(), Watchlist.watchlist_id).offset(offset).limit(limit).all()
    return [public_entry(r) for r in rows]


def create_entry(db: Session, payload: WatchlistCreate, user: User) -> dict:
    now = datetime.now(timezone.utc)
    if payload.expires_at and payload.expires_at <= now:
        raise Invalid("expires_at phải nằm trong tương lai")
    effective_from = payload.effective_from or now
    if payload.expires_at and payload.expires_at <= effective_from:
        raise Invalid("expires_at phải sau thời điểm hiệu lực")
    row = Watchlist(
        entity_type=payload.entity_type, entity_value=normalize_entity(db, payload.entity_type, payload.entity_value),
        source=payload.source, reason=payload.reason, added_by=user.user_id, is_active=True,
        effective_from=effective_from, expires_at=payload.expires_at,
    )
    db.add(row)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflict("Thực thể này đang có một mục theo dõi hiệu lực") from None
    write_audit(db, user_id=user.user_id, action="CREATE_WATCHLIST", target_table="watchlist",
                target_id=str(row.watchlist_id), target_code=row.watchlist_code, after_value=public_entry(row))
    db.commit()
    return public_entry(row)


def update_entry(db: Session, watchlist_id, payload: WatchlistUpdate, user: User) -> dict:
    row = db.get(Watchlist, watchlist_id, with_for_update=True)
    if not row:
        raise NotFound("Không tìm thấy mục theo dõi")
    if payload.expires_at and payload.expires_at <= datetime.now(timezone.utc):
        raise Invalid("expires_at phải nằm trong tương lai")
    before = public_entry(row)
    if payload.is_active is not None:
        row.is_active = payload.is_active
    row.reason = payload.reason
    # PATCH: chỉ đổi hạn khi request có gửi trường này (gửi null = bỏ hạn).
    if "expires_at" in payload.model_fields_set:
        if payload.expires_at and payload.expires_at <= row.effective_from:
            raise Invalid("expires_at phải sau thời điểm hiệu lực")
        row.expires_at = payload.expires_at
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise Conflict("Thực thể này đang có một mục theo dõi hiệu lực khác") from None
    write_audit(db, user_id=user.user_id, action="UPDATE_WATCHLIST", target_table="watchlist",
                target_id=str(watchlist_id), target_code=row.watchlist_code, before_value=before,
                after_value=public_entry(row), reason=payload.reason)
    db.commit()
    return public_entry(row)


def deactivate_entry(db: Session, watchlist_id, reason: str, user: User) -> dict:
    row = db.get(Watchlist, watchlist_id, with_for_update=True)
    if not row:
        raise NotFound("Không tìm thấy mục theo dõi")
    before = public_entry(row)
    row.is_active = False
    write_audit(db, user_id=user.user_id, action="DEACTIVATE_WATCHLIST", target_table="watchlist",
                target_id=str(watchlist_id), target_code=row.watchlist_code, before_value=before,
                after_value=public_entry(row), reason=reason)
    db.commit()
    return public_entry(row)
