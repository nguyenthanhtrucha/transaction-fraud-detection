"""Run via tests/run_integration.py; never run these writes on the demo DB."""
import hashlib
import os
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')
from app.core.config import settings
from app.core import regulatory
from app.db.models import (
    Alert, AuthEvent, CustomerDevice, Device, Evidence, Rule, Transaction, TransactionRuleMatch, User, Watchlist,
)
from app.rules.frd_rules import FRD02NewDevice
from app.rules.parameters import DEFAULT_PARAMETERS
from app.monitoring.pipeline import evaluate_transaction
from app.monitoring.context_builder import build_context
from app.rules.engine import evaluate_all_rules
from tests.support.factories import M, NOW, configure, tx

ROOT = Path(__file__).resolve().parents[2]


def results(db, current):
    return {r.rule_code: r for r in evaluate_all_rules(db, build_context(db, current))}


def test_movement_windows_and_currency(db, entities):
    (a, b, c, d), device = entities
    tx(db, b.account_id, a.account_id, 1000, hours=5)
    tx(db, c.account_id, a.account_id, 2000, hours=20)
    tx(db, a.account_id, d.account_id, 900, hours=8)
    tx(db, a.account_id, d.account_id, 99, hours=.5)
    tx(db, a.account_id, d.account_id, 101, hours=.25)
    tx(db, a.account_id, d.account_id, 999999, hours=.1, currency='USD')
    tx(db, a.account_id, d.account_id, 500, hours=.2, transaction_type='QR_PAYMENT')  # thanh toán: không phải dịch chuyển tiền
    current = tx(db, a.account_id, b.account_id, 99)
    ctx = build_context(db, current)
    assert ctx.rule_contexts['TM-02'].inbound_window.total_amount == 1000
    assert ctx.rule_contexts['TM-02'].outbound_window.total_amount == 200
    assert ctx.rule_contexts['TM-03'].inbound_window.total_amount == 3000
    assert ctx.rule_contexts['TM-03'].outbound_window.total_amount == 1100


def test_eft_structuring_counts_near_threshold_transfers(db, entities):
    (a, b, c, d), device = entities
    tx(db, a.account_id, b.account_id, 480 * M, hours=3)
    tx(db, a.account_id, b.account_id, 490 * M, hours=1)
    tx(db, a.account_id, b.account_id, 300 * M, hours=2)   # ngoài dải sát ngưỡng
    current = tx(db, a.account_id, b.account_id, 470 * M)
    ctx = build_context(db, current)
    assert ctx.rule_contexts['TM-01'].structuring_kind == 'EFT'
    assert ctx.rule_contexts['TM-01'].near_threshold_eft_count == 3
    assert results(db, current)['TM-01'].matched
    assert ctx.regulatory_flags == []   # dưới 500 triệu: không thuộc diện báo cáo chuyển tiền điện tử


def test_cash_structuring_by_day_and_large_cash_flag(db, entities):
    (a, b, c, d), device = entities
    for days, amount in ((2, 380 * M), (1, 390 * M)):
        tx(db, None, a.account_id, amount, hours=24 * days, transaction_type='CASH_DEPOSIT', channel='COUNTER')
    current = tx(db, None, a.account_id, 395 * M, transaction_type='CASH_DEPOSIT', channel='COUNTER')
    ctx = build_context(db, current).rule_contexts['TM-01']
    assert ctx.structuring_kind == 'CASH' and ctx.near_threshold_cash_days == 3
    assert results(db, current)['TM-01'].matched
    # Cùng khách hàng nộp thêm trong ngày: tổng ≥ 400 triệu -> thuộc diện báo cáo, không còn "sát ngưỡng".
    second = tx(db, None, b.account_id, 20 * M, hours=-0.01, transaction_type='CASH_DEPOSIT', channel='COUNTER')
    root = build_context(db, second)
    assert regulatory.FLAG_LVTR_CASH in root.regulatory_flags
    assert not results(db, second)['TM-01'].matched


def test_large_cash_flag_aggregates_deposits_and_withdrawals(db, entities):
    """Luật PCRT cộng mọi giao dịch tiền mặt trong ngày, không tách chiều."""
    (a, b, c, d), device = entities
    tx(db, None, a.account_id, 250 * M, hours=.1,
       transaction_type='CASH_DEPOSIT', channel='COUNTER')
    current = tx(db, a.account_id, None, 150 * M,
                 transaction_type='CASH_WITHDRAWAL', channel='COUNTER')
    root = build_context(db, current)
    assert regulatory.FLAG_LVTR_CASH in root.regulatory_flags
    assert root.rule_contexts['TM-01'].cash_day_total == 400 * M


def test_velocity_includes_current_and_respects_configured_minutes(db, entities):
    (a, b, c, d), device = entities
    tx(db, a.account_id, b.account_id, hours=2/60, device_id=device.device_id)
    tx(db, a.account_id, b.account_id, hours=.5/60, currency='USD', device_id=device.device_id)
    current = tx(db, a.account_id, b.account_id, device_id=device.device_id)
    configure(db, 'FRD-01', W_minutes=1, N_count=2)
    ctx = build_context(db, current)
    assert ctx.rule_contexts['FRD-01'].velocity_by_account.count == 2
    assert ctx.rule_contexts['FRD-01'].velocity_by_device.count == 2
    assert results(db, current)['FRD-01'].matched


def test_auth_events_config_time_account_disable_and_no_double_count(db, entities):
    (a, b, c, d), device = entities
    configure(db, 'AUTH-SIG-01', W_hours=.5, N_otp_failures=3, S_otp=.7, S_threshold=.6)
    for account, hours in [(a, .1), (a, .2), (a, .3), (a, 1), (b, .1), (a, -1)]:
        db.add(AuthEvent(source_event_id=uuid4(), account_id=account.account_id, event_type='OTP_FAILED',
                         occurred_at=NOW - timedelta(hours=hours)))
    current = tx(db, a.account_id, b.account_id, device_id=device.device_id)
    ctx = build_context(db, current).rule_contexts['FRD-02']
    assert ctx.auth_signal_score == .7 and ctx.auth_failed_otp_count == 3
    assert ctx.auth_signal_triggered and len(ctx.auth_event_ids) == 3
    # Same OTP evidence cannot satisfy two extra signals when IP evidence is absent.
    assert not FRD02NewDevice('FRD-02', .5, DEFAULT_PARAMETERS['FRD-02']).evaluate(ctx).matched
    db.get(Rule, 'AUTH-SIG-01').is_active = False
    db.flush()
    assert not build_context(db, current).rule_contexts['FRD-02'].auth_signal_triggered


def test_missing_ip_future_device_and_watchlist_validity(db, entities):
    (a, b, c, d), device = entities
    binding = db.get(CustomerDevice, (a.customer_id, device.device_id))
    binding.first_seen_at = binding.last_seen_at = NOW + timedelta(minutes=1)
    current = tx(db, a.account_id, b.account_id, device_id=device.device_id)
    ctx = build_context(db, current)
    assert not ctx.ip_is_new
    assert not ctx.rule_contexts['FRD-02'].device_is_new
    foreign = tx(db, a.account_id, b.account_id, ip_address='192.0.2.7', ip_country_code='IR')
    watch = Watchlist(entity_type='COUNTRY', entity_value='IR', source='FATF', reason='test',
                      effective_from=NOW - timedelta(days=1), expires_at=NOW)
    db.add(watch)
    db.flush()
    assert not build_context(db, foreign).is_watchlisted_country
    watch.expires_at = NOW + timedelta(hours=1)
    db.flush()
    assert build_context(db, foreign).is_watchlisted_country


def test_watchlist_uses_business_keys_for_destination(db, entities):
    (a, b, c, d), device = entities
    db.add(Watchlist(entity_type='ACCOUNT', entity_value=b.account_number, source='LAW_ENFORCEMENT',
                     reason='test', effective_from=NOW - timedelta(days=1)))
    db.flush()
    assert build_context(db, tx(db, a.account_id, b.account_id)).is_watchlisted_destination


def test_baseline_config_and_decimal_precision(db, entities):
    (a, b, c, d), device = entities
    for amount, hours in ((100, 30), (Decimal('0.10'), 1), (Decimal('0.30'), 2)):
        tx(db, a.account_id, b.account_id, amount, hours=hours, currency='USD')
    configure(db, 'TM-05', W_baseline_days=1, N_min_history=2)
    current = tx(db, a.account_id, b.account_id, 10, currency='USD')
    baseline = build_context(db, current).rule_contexts['TM-05'].baseline
    assert baseline.mean_amount == Decimal('.20') and baseline.stddev_amount == Decimal('.10')
    assert baseline.has_enough_history


def test_vnd_amounts_are_whole_and_source_fields_immutable(db, entities):
    (a, b, c, d), device = entities
    with pytest.raises(DBAPIError):
        with db.begin_nested():
            tx(db, a.account_id, b.account_id, Decimal('100.50'))
    current = tx(db, a.account_id, b.account_id, 100)
    db.commit()
    with pytest.raises(DBAPIError):
        with db.begin_nested():
            db.execute(text('UPDATE transactions SET amount = 1 WHERE transaction_id = :id'), {'id': current.transaction_id})
    with pytest.raises(DBAPIError):
        with db.begin_nested():
            db.execute(text('DELETE FROM transactions WHERE transaction_id = :id'), {'id': current.transaction_id})
    assert current.transaction_ref.startswith('TXN-')


def test_cycle_requires_current_edge_value_and_time(db, entities):
    (a, b, c, d), device = entities
    amount = 100 * M
    tx(db, a.account_id, b.account_id, amount, hours=2)
    tx(db, b.account_id, a.account_id, amount, hours=1)
    current = tx(db, a.account_id, c.account_id, amount)
    assert not results(db, current)['TM-04'].matched
    tx(db, c.account_id, a.account_id, amount * Decimal('0.97'), hours=2)
    configure(db, 'TM-04', W_hours=1)
    assert not results(db, current)['TM-04'].matched
    configure(db, 'TM-04', W_hours=3)
    assert results(db, current)['TM-04'].matched


def test_version_snapshot_survives_later_configuration_change(db, entities):
    (a, b, c, d), device = entities
    current = tx(db, a.account_id, b.account_id, 10)
    configure(db, 'FRD-01', N_count=1)
    ctx = build_context(db, current)
    version = db.get(Rule, 'FRD-01').version
    row = db.get(Rule, 'FRD-01')
    row.parameters = {**row.parameters, 'N_count': 100}
    row.version += 1
    db.flush()
    result = {r.rule_code: r for r in evaluate_all_rules(db, ctx)}['FRD-01']
    assert result.matched and result.rule_version == version
    assert result.matched_signals['parameters']['N_count'] == 1


def test_rule_matches_are_stored_per_transaction_even_below_threshold(db, entities):
    (a, b, c, d), device = entities
    current = tx(db, a.account_id, b.account_id, 10)
    configure(db, 'FRD-01', N_count=1)
    outcome = evaluate_transaction(db, current.transaction_id, Decimal('99'))
    assert outcome['status'] == 'APPROVED' and not outcome['alert_created']
    codes = {m.rule_code for m in db.query(TransactionRuleMatch).filter_by(transaction_id=current.transaction_id)}
    assert 'FRD-01' in codes
    assert db.get(Transaction, current.transaction_id).scored_at is not None


def test_rule_api_validation_rbac_versions_and_audit(db, client, actors):
    admin = actors['ADMIN']['headers']
    analyst = actors['ANALYST']['headers']
    row = next(r for r in client.get('/rules', headers=admin).json() if r['rule_code'] == 'AUTH-SIG-01')
    payload = {'parameters': row['parameters'], 'weight': 0, 'is_active': True, 'expected_version': row['version'],
               'reason': 'Review calibration'}
    path = '/rules/AUTH-SIG-01'
    assert client.put(path, json=payload, headers=analyst).status_code == 403
    assert client.put(path, json={**payload, 'weight': .5}, headers=admin).status_code == 422
    assert client.put(path, json={**payload, 'parameters': {**payload['parameters'], 'W_hours': 0}}, headers=admin).status_code == 422
    assert client.put(path, json={**payload, 'parameters': {**payload['parameters'], 'unknown': 10}}, headers=admin).status_code == 422
    res = client.put(path, json=payload, headers=admin)
    assert res.status_code == 200 and res.json()['version'] == row['version'] + 1
    assert client.put(path, json=payload, headers=admin).status_code == 409
    versions = client.get(path + '/versions', headers=admin).json()
    assert versions[0]['version'] == row['version'] + 1 and versions[0]['change_reason'] == 'Review calibration'
    logs = client.get('/audit-logs?action=UPDATE_RULE&target_id=AUTH-SIG-01', headers=admin)
    assert logs.status_code == 200 and logs.json()[0]['reason'] == 'Review calibration'
    assert logs.json()[0]['target_code'] == 'AUTH-SIG-01'
    assert client.get('/audit-logs', headers=analyst).status_code == 403


def test_login_unknown_users_and_user_management(client, actors):
    assert client.post('/auth/login', json={'username': 'missing-' + uuid4().hex, 'password': 'wrong'}).status_code == 401
    admin = actors['ADMIN']['headers']
    name = 'api-' + uuid4().hex[:15]
    payload = {'username': name, 'email': name + '@test.local', 'full_name': 'Test user',
               'password': 'SafePassword123!', 'role': 'ANALYST'}
    response = client.post('/users', json=payload, headers=admin)
    assert response.status_code == 201
    assert 'password' not in response.text
    assert client.post('/users', json=payload, headers=admin).status_code == 409
    uid = response.json()['user_id']
    assert client.patch('/users/' + uid, json={'role': 'ANALYST', 'is_active': False, 'reason': 'Disable test user'},
                        headers=admin).status_code == 200
    assert client.post('/auth/login', json={'username': name, 'password': 'SafePassword123!'}).status_code == 401


def test_ingestion_contract_conflicts_devices_and_auth_events(db, entities, client, monkeypatch):
    (a, b, c, d), device = entities
    raw = 'integration-source-key'
    monkeypatch.setattr(settings, 'ingestion_api_key_hash', hashlib.sha256(raw.encode()).hexdigest())
    headers = {'X-API-Key': raw}
    payload = {'idempotency_key': uuid4().hex, 'occurred_at': NOW.isoformat(), 'amount': 100000,
               'transaction_type': 'TRANSFER', 'channel': 'MOBILE_BANKING',
               'source_account_number': a.account_number, 'destination_account_number': b.account_number,
               'description': 'NGUYEN THI ANH chuyen tien'}
    bad_cases = [
        {'ip_address': 'not-ip'}, {'occurred_at': '2026-01-01T12:00:00'},
        {'source_account_number': '100799999990'}, {'amount': '0.001'}, {'amount': 'NaN'}, {'amount': '100.50'},
        {'ip_country_code': 'IR'}, {'transaction_type': 'CASH_DEPOSIT', 'channel': 'COUNTER'},
        {'channel': 'ATM', 'device': {'fingerprint': 'a' * 64, 'device_type': 'MOBILE'}},
        {'transaction_type': 'PURCHASE'},
    ]
    for bad in bad_cases:
        assert client.post('/transactions', json={**payload, **bad}, headers=headers).status_code == 422, bad
    first = client.post('/transactions', json=payload, headers=headers)
    assert first.status_code == 202 and first.json()['transaction_ref'].startswith('TXN-')
    assert client.post('/transactions', json=payload, headers=headers).json()['transaction_id'] == first.json()['transaction_id']
    assert client.post('/transactions', json={**payload, 'amount': 101000}, headers=headers).status_code == 409

    fingerprint = hashlib.sha256(uuid4().bytes).hexdigest()
    with_device = {**payload, 'idempotency_key': uuid4().hex,
                   'device': {'fingerprint': fingerprint, 'device_type': 'MOBILE', 'os_name': 'Android 16'}}
    assert client.post('/transactions', json=with_device, headers=headers).status_code == 202
    db.expire_all()
    registered = db.query(Device).filter_by(device_fingerprint=fingerprint).one()
    assert db.get(CustomerDevice, (a.customer_id, registered.device_id)) is not None

    event = {'event_id': str(uuid4()), 'account_number': a.account_number, 'occurred_at': NOW.isoformat(),
             'event_type': 'OTP_FAILED'}
    assert client.post('/auth-events', json=event, headers=headers).status_code == 202
    assert client.post('/auth-events', json=event, headers=headers).status_code == 202
    assert client.post('/auth-events', json={**event, 'event_type': 'LOGIN_UNTRUSTED'}, headers=headers).status_code == 409


def test_str_workflow_snapshot_hash_pdf_and_database_lock(db, entities, client, actors):
    (a, b, c, d), device = entities
    analyst = actors['ANALYST']['headers']
    compliance = actors['COMPLIANCE_OFFICER']['headers']
    admin = actors['ADMIN']['headers']
    current = tx(db, a.account_id, b.account_id, 90 * M, device_id=device.device_id, ip_address='203.0.113.9')
    configure(db, 'FRD-01', N_count=1)
    result = evaluate_transaction(db, current.transaction_id, Decimal('25'))
    alert = db.query(Alert).filter_by(transaction_id=current.transaction_id).one()
    assert alert.alert_code.startswith('ALT-') and result['alert_code'] == alert.alert_code
    assert client.post(f'/alerts/{alert.alert_id}/acknowledge', headers=analyst).status_code == 200
    case = client.post(f'/alerts/{alert.alert_id}/case', headers=analyst).json()
    assert case['case_code'].startswith('CASE-')
    cid = case['case_id']
    cp = f'/cases/{cid}/transition'
    assert client.post(cp, json={'status': 'INVESTIGATING'}, headers=analyst).status_code == 200
    content = 'Bằng chứng kiểm thử: giao dịch nghi vấn và nhật ký xác thực.\n'.encode('utf-8')
    upload = client.post(f'/cases/{cid}/evidence', files={'file': ('../evidence.txt', content)},
                         data={'expected_sha256': hashlib.sha256(content).hexdigest()}, headers=analyst)
    assert upload.status_code == 201, upload.text
    eid = upload.json()['evidence_id']
    assert upload.json()['file_name'] == 'evidence.txt' and upload.json()['evidence_code'].startswith('EVD-')
    assert client.post(f'/cases/{cid}/evidence', files={'file': ('bad.txt', content)},
                       data={'expected_sha256': '0' * 64}, headers=analyst).status_code == 422
    narrative = 'Nội dung điều tra từ dữ liệu kiểm thử. Không mặc định kết luận khi chưa có bằng chứng.\n' * 20
    created = client.post('/reports', json={'case_id': cid, 'narrative': narrative}, headers=analyst)
    assert created.status_code == 201, created.text
    report = created.json()
    rid = report['report_id']
    rp = '/reports/' + rid
    assert report['report_code'].startswith('STR-')
    assert client.post(rp + '/approve', json={'expected_version': 1}, headers=compliance).status_code == 409
    assert client.post(rp + '/submit', json={'expected_version': 1}, headers=analyst).status_code == 409
    assert client.post(cp, json={'status': 'PENDING_APPROVAL', 'conclusion': 'CONFIRMED_AML'}, headers=analyst).status_code == 200
    submitted = client.post(rp + '/submit', json={'expected_version': 1}, headers=analyst)
    assert submitted.status_code == 200, submitted.text
    report = submitted.json()
    assert client.patch(rp, json={'expected_version': report['version'], 'narrative': 'Changed narrative after submission'},
                        headers=analyst).status_code == 409
    assert client.post(rp + '/approve', json={'expected_version': report['version']}, headers=admin).status_code == 403
    assert client.post(rp + '/approve', json={'expected_version': report['version']}, headers=compliance).status_code == 409
    returned = client.post(rp + '/return', json={'expected_version': report['version'], 'reason': 'Bổ sung nội dung điều tra'},
                           headers=compliance)
    assert returned.status_code == 200
    report = client.post(rp + '/submit', json={'expected_version': returned.json()['version']}, headers=analyst).json()
    assert client.post(cp, json={'status': 'CLOSED'}, headers=compliance).status_code == 200
    evidence = db.get(Evidence, eid)
    path = Path(settings.evidence_storage_dir) / evidence.storage_path
    path.write_bytes(b'tampered')
    assert client.post(rp + '/approve', json={'expected_version': report['version']}, headers=compliance).status_code == 409
    path.write_bytes(content)
    # Changing a user's role cannot bypass the maker/checker identity check.
    actor = db.get(User, actors['ANALYST']['id'])
    actor.role = 'COMPLIANCE_OFFICER'
    db.commit()
    assert client.post(rp + '/approve', json={'expected_version': report['version']}, headers=analyst).status_code == 403
    actor.role = 'ANALYST'
    db.commit()
    approved = client.post(rp + '/approve', json={'expected_version': report['version']}, headers=compliance)
    assert approved.status_code == 200, approved.text
    assert approved.json()['is_locked'] and approved.json()['snapshot'] == report['snapshot']
    assert client.patch(rp, json={'expected_version': approved.json()['version'], 'narrative': 'Cannot overwrite approved report'},
                        headers=analyst).status_code == 409
    for statement in ["UPDATE str_sar_reports SET narrative='invalid' WHERE report_id=:id",
                      'DELETE FROM str_sar_reports WHERE report_id=:id']:
        with pytest.raises(DBAPIError):
            with db.begin_nested():
                db.execute(text(statement), {'id': rid})
    current.risk_score = Decimal('40')
    current.risk_level = 'MEDIUM'
    db.commit()
    pdf = client.get(rp + '/pdf', headers=analyst)
    assert pdf.status_code == 200 and pdf.content.startswith(b'%PDF-')
    snapshot_tx = client.get(rp, headers=analyst).json()['snapshot']['alerts'][0]['transaction']
    assert snapshot_tx['risk_score'] == str(Decimal(str(result['risk_score'])).quantize(Decimal('.01')))
    (ROOT / '.local/STR_SAR_verified.pdf').write_bytes(pdf.content)
    path.write_bytes(b'tampered again')
    assert client.get(rp + '/pdf', headers=analyst).status_code == 409
    path.write_bytes(content)
