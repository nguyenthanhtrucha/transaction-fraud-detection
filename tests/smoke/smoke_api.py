"""Exercise the running local API against real PostgreSQL.

Writes test records: run it against a dedicated database (tmfd_feedback) with its own
API/worker, as described in tests/README.md — never against the demo database.
"""
import hashlib
import json
import os
import secrets
import sys
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID, uuid4

import httpx

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'apps' / 'api'))
from app.core.ids import make_account_number
from app.db.session import SessionLocal
from app.db.models import Account, Alert, AuthEvent, Customer, Transaction
from app.rules.base import RuleResult
from app.monitoring.pipeline import evaluate_transaction
from app.monitoring.auth_signals import load_auth_signals

ANALYST = os.environ.get('SMOKE_ANALYST', 'mainth')
COMPLIANCE = os.environ.get('SMOKE_COMPLIANCE', 'khoavm')
ADMIN = os.environ.get('SMOKE_ADMIN', 'longhd')


def demo_password() -> str:
    """DEMO_USER_PASSWORD, else the password scripts/start-local.ps1 saved for the demo accounts."""
    password = os.environ.get('DEMO_USER_PASSWORD')
    if not password:
        saved = ROOT / '.local' / 'demo-password.txt'
        password = saved.read_text(encoding='utf-8').strip() if saved.exists() else ''
    if not password:
        sys.exit('Đặt DEMO_USER_PASSWORD (mật khẩu tài khoản demo) trước khi chạy smoke test')
    return password


PASSWORD = demo_password()


def account_number():
    return make_account_number('10', f'{secrets.randbelow(1000):03d}', secrets.randbelow(10**6))


def main():
    # SMOKE_API_URL cho phép chạy vào một API riêng (DB test) thay vì API demo 8001.
    client = httpx.Client(base_url=os.environ.get('SMOKE_API_URL', 'http://127.0.0.1:8001'), timeout=30)

    def call(method, path, expected=200, **kw):
        res = client.request(method, path, **kw)
        assert res.status_code == expected, (method, path, res.status_code, res.text)
        return res.json()

    headers = {}
    for user in (ANALYST, COMPLIANCE, ADMIN):
        token = call('POST', '/auth/login', json={'username': user, 'password': PASSWORD})['access_token']
        headers[user] = {'Authorization': f'Bearer {token}'}
    ah, ch, adh = headers[ANALYST], headers[COMPLIANCE], headers[ADMIN]
    call('GET', '/alerts', expected=403)
    now = datetime.now(timezone.utc) - timedelta(seconds=2)
    with SessionLocal() as db:
        customer = Customer(full_name='Khách hàng kiểm thử API', customer_type='INDIVIDUAL',
                            risk_level='LOW', province_code='79')
        db.add(customer)
        db.flush()
        a = Account(account_number=account_number(), customer_id=customer.customer_id, account_type='BANK',
                    opened_at=now - timedelta(days=400))
        b = Account(account_number=account_number(), customer_id=customer.customer_id, account_type='BANK',
                    opened_at=now - timedelta(days=400))
        db.add_all([a, b])
        db.commit()
        a_id, b_id, a_no, b_no = a.account_id, b.account_id, a.account_number, b.account_number
    # Integration key if present, else the local demo key written by start-local.ps1.
    key_file = ROOT / '.local/ingestion-key.txt'
    if not key_file.exists():
        key_file = ROOT / '.local/live-demo-api-key.txt'
    key = {'X-API-Key': key_file.read_text(encoding='utf-8').strip()}

    event_ids = []
    for i in range(2):
        payload = {'event_id': str(uuid4()), 'account_number': a_no,
                   'occurred_at': (now - timedelta(minutes=2, seconds=i)).isoformat(), 'event_type': 'OTP_FAILED'}
        event_ids.append(UUID(payload['event_id']))
        call('POST', '/auth-events', 202, json=payload, headers=key)
        call('POST', '/auth-events', 202, json=payload, headers=key)
    call('POST', '/auth-events', 401, json=payload, headers={'X-API-Key': 'invalid'})
    call('POST', '/auth-events', 409, json={**payload, 'event_type': 'LOGIN_UNTRUSTED'}, headers=key)
    call('POST', '/auth-events', 422, json={**payload, 'event_id': str(uuid4()),
                                            'occurred_at': (now + timedelta(days=1)).isoformat()}, headers=key)
    with SessionLocal() as db:
        assert load_auth_signals(db, a_id, now) == (0.5, 2)
        assert load_auth_signals(db, b_id, now) == (0.0, 0)
        assert load_auth_signals(db, a_id, now - timedelta(hours=1)) == (0.0, 0)
        assert load_auth_signals(db, a_id, now + timedelta(hours=3)) == (0.0, 0)
        assert db.query(AuthEvent).filter(AuthEvent.source_event_id.in_(event_ids)).count() == 2

    fingerprint = hashlib.sha256(uuid4().bytes).hexdigest()

    def ingest():
        # Thiết bị lạ + IP lạ + OTP sai ngay trước đó → FRD-02/FRD-04 phải tạo cảnh báo.
        payload = {'idempotency_key': 'SMK-' + uuid4().hex, 'occurred_at': now.isoformat(), 'amount': 100000,
                   'transaction_type': 'TRANSFER', 'channel': 'MOBILE_BANKING',
                   'source_account_number': a_no, 'destination_account_number': b_no,
                   'description': 'KIEM THU chuyen tien',
                   'device': {'fingerprint': fingerprint, 'device_type': 'MOBILE', 'os_name': 'Android 16'},
                   'ip_address': '203.0.113.123', 'ip_country_code': 'VN'}
        result = call('POST', '/transactions', 202, json=payload, headers=key)
        assert result['transaction_ref'].startswith('TXN-')
        tx_id = UUID(result['transaction_id'])
        for _ in range(100):
            with SessionLocal() as db:
                alert = db.query(Alert).filter_by(transaction_id=tx_id).first()
                if alert:
                    alert_id = str(alert.alert_id)
                    break
            time.sleep(.1)
        else:
            raise AssertionError('Background worker did not create alert')
        repeated = call('POST', '/transactions', 202, json=payload, headers=key)
        assert repeated['transaction_id'] == str(tx_id)
        with SessionLocal() as db:
            assert db.query(Alert).filter_by(transaction_id=tx_id).count() == 1
        return alert_id

    alert_id = ingest()
    path = f'/alerts/{alert_id}'
    call('POST', path + '/dismiss', 409, headers=ah, json={'reason': 'Must review first'})
    # Claim → analyse → open case is Analyst-only; Compliance and Admin are peers, not analysts.
    call('POST', path + '/case', 403, headers=ch)
    call('POST', path + '/case', 403, headers=adh)
    call('POST', path + '/acknowledge', 403, headers=ch)
    call('POST', path + '/acknowledge', 403, headers=adh)
    call('POST', path + '/acknowledge', headers=ah)
    call('POST', path + '/acknowledge', 409, headers=ah)
    opened = call('POST', path + '/case', headers=ah)
    case_id = opened['case_id']
    assert opened['case_code'].startswith('CASE-')
    call('POST', path + '/case', 409, headers=ah)
    cp = f'/cases/{case_id}/transition'
    call('POST', cp, 409, headers=ch, json={'status': 'CLOSED'})
    call('POST', cp, headers=ah, json={'status': 'INVESTIGATING'})
    call('POST', cp, 422, headers=ah, json={'status': 'PENDING_APPROVAL'})
    call('POST', cp, headers=ah, json={'status': 'PENDING_APPROVAL', 'conclusion': 'FALSE_POSITIVE'})
    call('POST', cp, 403, headers=ah, json={'status': 'CLOSED'})
    call('POST', cp, headers=ch, json={'status': 'CLOSED'})
    call('POST', cp, 409, headers=ch, json={'status': 'INVESTIGATING'})
    assert call('GET', path + '/explanation', headers=ah)['status'] == 'CLOSED'
    second = '/alerts/' + ingest()
    call('POST', second + '/acknowledge', headers=ah)
    call('POST', second + '/dismiss', headers=ah, json={'reason': 'Synthetic false positive'})
    call('POST', second + '/case', 409, headers=ah)
    # Opening a case straight from an OPEN alert auto-claims it (OPEN → IN_REVIEW → ESCALATED).
    third = '/alerts/' + ingest()
    call('POST', third + '/case', headers=ah)
    assert call('GET', third, headers=ah)['status'] == 'ESCALATED'
    summary = call('GET', '/dashboard/summary', headers=ah)
    assert summary['transactions']['total'] > 0
    from concurrent.futures import ThreadPoolExecutor
    from unittest.mock import patch
    for contribution, expected in [(0.2499, 'APPROVED'), (0.25, 'FLAGGED')]:
        with SessionLocal() as db:
            tx = Transaction(idempotency_key='SMK-boundary-' + uuid4().hex, occurred_at=now, amount=100000,
                             transaction_type='TRANSFER', channel='MOBILE_BANKING',
                             source_account_id=a_id, destination_account_id=b_id)
            db.add(tx)
            db.commit()
            tx_id = tx.transaction_id

        def worker():
            with SessionLocal() as db:
                return evaluate_transaction(db, tx_id, Decimal('25'))
        with patch('app.monitoring.pipeline.evaluate_all_rules', return_value=[
                RuleResult(rule_code='TM-06', matched=True, contribution=contribution, rule_version=1)]):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(lambda _: worker(), range(2)))
        assert all(r['status'] == expected for r in results)
        assert sum(bool(r.get('skipped')) for r in results) == 1
        with SessionLocal() as db:
            assert db.query(Alert).filter_by(transaction_id=tx_id).count() == (expected == 'FLAGGED')
    (ROOT / '.local/api-smoke.json').write_text(json.dumps({'status': 'PASS', 'case_id': case_id, 'checks': [
        'login/RBAC', 'auth events by account number/time isolation/idempotency',
        'ingestion by account number + device fingerprint/idempotency', 'alert invalid/valid transitions',
        'case full lifecycle/approval', 'dashboard', '24.99/25 alert threshold',
        'concurrent worker duplicate delivery']}), encoding='utf-8')
    print('PASS: real HTTP API + PostgreSQL smoke tests')


if __name__ == '__main__':
    main()
