"""Ingestion of source-system events: transactions and authentication evidence.

A transaction is committed together with its outbox job before the API answers 202,
so an accepted transaction is never lost. Replaying the same idempotency key with the
same content is not processed twice; the same key with different content is a 409.
"""
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.errors import Conflict, Invalid, NotFound
from app.db.models import Account, AuthEvent, Transaction
from app.monitoring.queue import enqueue
from app.realtime import events
from app.transactions.devices import register_device_use
from app.transactions.queries import feed_row
from app.transactions.schemas import AuthEventIngest, TransactionAccepted, TransactionIngest


def _account_by_number(db: Session, number: str | None) -> Account | None:
    if number is None:
        return None
    account = db.scalar(select(Account).where(Account.account_number == number))
    if account is None:
        raise Invalid(f"Không tìm thấy tài khoản {number}")
    return account


def ingest_transaction(db: Session, payload: TransactionIngest) -> TransactionAccepted:
    source = _account_by_number(db, payload.source_account_number)
    destination = _account_by_number(db, payload.destination_account_number)
    device_id = None
    if payload.device is not None:
        # Thiết bị thuộc về người khởi tạo giao dịch (chủ tài khoản nguồn).
        device_id = register_device_use(
            db, fingerprint=payload.device.fingerprint, device_type=payload.device.device_type,
            os_name=payload.device.os_name, customer_id=source.customer_id, seen_at=payload.occurred_at)
    values = {
        "idempotency_key": payload.idempotency_key,
        "occurred_at": payload.occurred_at,
        "amount": payload.amount,
        "currency": payload.currency,
        "transaction_type": payload.transaction_type,
        "channel": payload.channel,
        "description": payload.description,
        "source_account_id": source.account_id if source else None,
        "destination_account_id": destination.account_id if destination else None,
        "device_id": device_id,
        "ip_address": str(payload.ip_address) if payload.ip_address else None,
        "ip_country_code": payload.ip_country_code,
    }
    # Idempotency: ON CONFLICT DO UPDATE ... RETURNING cho biết bản ghi mới hay đã có.
    row = db.execute(text("""
        INSERT INTO transactions
            (idempotency_key, occurred_at, amount, currency, transaction_type, channel, description,
             source_account_id, destination_account_id, device_id, ip_address, ip_country_code, status)
        VALUES
            (:idempotency_key, :occurred_at, :amount, :currency, :transaction_type, :channel, :description,
             :source_account_id, :destination_account_id, :device_id, :ip_address, :ip_country_code, 'PENDING')
        ON CONFLICT (idempotency_key)
        DO UPDATE SET idempotency_key = EXCLUDED.idempotency_key
        RETURNING transaction_id, transaction_ref, status, (xmax = 0) AS is_new_row
    """), values).first()
    if not row.is_new_row:
        existing = db.get(Transaction, row.transaction_id)
        stored = {name: getattr(existing, name) for name in values if name != "idempotency_key"}
        stored["ip_address"] = str(existing.ip_address) if existing.ip_address else None
        if any(stored[name] != value for name, value in values.items() if name != "idempotency_key"):
            db.rollback()
            raise Conflict('idempotency_key đã được dùng với dữ liệu giao dịch khác')
    if row.is_new_row:
        enqueue(db, row.transaction_id)
    db.commit()  # PHẢI commit trước khi trả 202 — không được mất giao dịch nếu tiến trình chết

    if row.is_new_row:
        # The feed event is emitted only after the commit; Redis fan-out is best effort
        # and the REST endpoint remains the source of truth.
        events.publish({"type": "transaction.created", "transaction": feed_row(db, row.transaction_id)})
        message = "Đã tiếp nhận, đang xử lý"
    else:
        message = "Giao dịch đã tồn tại (idempotency), không xử lý lại"
    return TransactionAccepted(transaction_id=row.transaction_id, transaction_ref=row.transaction_ref,
                               status=row.status, message=message)


def ingest_auth_event(db: Session, payload: AuthEventIngest) -> dict:
    account = db.scalar(select(Account).where(Account.account_number == payload.account_number))
    if account is None:
        raise NotFound("Không tìm thấy tài khoản")
    inserted = db.scalar(insert(AuthEvent).values(
        source_event_id=payload.event_id, account_id=account.account_id,
        event_type=payload.event_type, occurred_at=payload.occurred_at,
    ).on_conflict_do_nothing(index_elements=[AuthEvent.source_event_id]).returning(AuthEvent.auth_event_id))
    if inserted is None:
        existing = db.scalar(select(AuthEvent).where(AuthEvent.source_event_id == payload.event_id))
        if (existing.account_id != account.account_id or existing.event_type != payload.event_type
                or existing.occurred_at != payload.occurred_at):
            db.rollback()
            raise Conflict("event_id đã được dùng cho sự kiện khác")
    db.commit()
    return {"event_id": str(payload.event_id), "accepted": True}
