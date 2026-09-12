"""Test data builders for the integration and API suites (dedicated test DB only)."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from app.core.ids import make_account_number
from app.core.security import create_access_token, hash_password
from app.db.models import Account, Customer, CustomerDevice, Device, Rule, Transaction, User

NOW = datetime.now(timezone.utc) - timedelta(minutes=5)
M = Decimal('1000000')
PASSWORD = 'Integration123!'


def new_account_number(product='10'):
    return make_account_number(product, f'{secrets.randbelow(1000):03d}', secrets.randbelow(10**6))


def make_user(db, role, *, password=PASSWORD, active=True):
    """Committed user + ready-to-use bearer header."""
    name = 'it-' + uuid4().hex[:16]
    user = User(username=name, email=name + '@tmfd.test', full_name=role, role=role,
                password_hash=hash_password(password), is_active=active)
    db.add(user)
    db.commit()
    return {'id': user.user_id, 'name': name,
            'headers': {'Authorization': 'Bearer ' + create_access_token(str(user.user_id), role)}}


def make_entities(db):
    """One low-risk customer with four long-standing accounts and a trusted-for-now device."""
    customer = Customer(full_name='Nguyễn Thị Ánh', customer_type='INDIVIDUAL', risk_level='LOW',
                        province_code='79')
    db.add(customer)
    db.flush()
    accounts = [Account(account_number=new_account_number(), customer_id=customer.customer_id,
                        account_type='BANK', opened_at=NOW - timedelta(days=400)) for _ in range(4)]
    device = Device(device_fingerprint=hashlib.sha256(uuid4().bytes).hexdigest(), device_type='MOBILE',
                    first_seen_at=NOW, last_seen_at=NOW)
    db.add_all(accounts + [device])
    db.flush()
    db.add(CustomerDevice(customer_id=customer.customer_id, device_id=device.device_id,
                          first_seen_at=NOW, last_seen_at=NOW))
    db.commit()
    return accounts, device


def tx(db, src, dst, amount=100, hours=0, transaction_type='TRANSFER', channel='MOBILE_BANKING', **kwargs):
    row = Transaction(idempotency_key=uuid4().hex, occurred_at=NOW - timedelta(hours=hours),
                      amount=Decimal(str(amount)), transaction_type=transaction_type, channel=channel,
                      source_account_id=src, destination_account_id=dst, **kwargs)
    db.add(row)
    db.flush()
    return row


def configure(db, code, **kwargs):
    rule = db.get(Rule, code)
    rule.parameters = {**rule.parameters, **kwargs}
    db.flush()
