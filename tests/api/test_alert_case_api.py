"""Alert triage and case investigation rules enforced by the API."""
import os
from decimal import Decimal

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from app.core.config import settings
from app.db.models import Alert
from app.monitoring.pipeline import evaluate_transaction
from tests.support.factories import configure, make_user, tx

NARRATIVE = 'Nội dung điều tra kiểm thử quyền phụ trách vụ việc và báo cáo.'


def new_alert(db, entities):
    (a, b, c, d), device = entities
    current = tx(db, a.account_id, b.account_id, 5_000_000)
    configure(db, 'FRD-01', N_count=1)
    evaluate_transaction(db, current.transaction_id, Decimal('25'))
    return db.query(Alert).filter_by(transaction_id=current.transaction_id).one()


def open_case(client, db, entities, analyst):
    alert = new_alert(db, entities)
    res = client.post(f'/alerts/{alert.alert_id}/case', headers=analyst['headers'])
    assert res.status_code == 200, res.text
    return res.json()['case_id'], alert


def test_alert_triage_belongs_to_the_assigned_analyst(client, db, entities, actors):
    alert = new_alert(db, entities)
    path, owner, other = f'/alerts/{alert.alert_id}', actors['ANALYST'], make_user(db, 'ANALYST')
    reason = {'reason': 'Khớp hồ sơ giao dịch đã biết'}
    assert client.post(path + '/dismiss', json=reason, headers=owner['headers']).status_code == 409  # claim first
    assert client.post(path + '/acknowledge', headers=actors['COMPLIANCE_OFFICER']['headers']).status_code == 403
    assert client.post(path + '/acknowledge', headers=owner['headers']).status_code == 200
    assert client.post(path + '/acknowledge', headers=other['headers']).status_code == 409
    assert client.post(path + '/dismiss', json=reason, headers=other['headers']).status_code == 403
    assert client.post(path + '/case', headers=other['headers']).status_code == 403
    assert client.post(path + '/dismiss', json={'reason': 'ok'}, headers=owner['headers']).status_code == 422
    dismissed = client.post(path + '/dismiss', json=reason, headers=owner['headers'])
    assert dismissed.status_code == 200 and dismissed.json()['status'] == 'DISMISSED'
    assert client.post(path + '/case', headers=owner['headers']).status_code == 409
    detail = client.get(path, headers=actors['ADMIN']['headers']).json()
    assert detail['dismiss_reason'] == reason['reason']
    assert [entry['action'] for entry in detail['timeline']] == ['DISMISS_ALERT', 'ACKNOWLEDGE_ALERT']


def test_alert_list_filters_and_envelope(client, db, entities, actors):
    alert = new_alert(db, entities)
    headers = actors['ANALYST']['headers']
    envelope = client.get('/alerts', params={'status_filter': 'OPEN,IN_REVIEW', 'unassigned': True,
                                             'envelope': True}, headers=headers).json()
    assert any(item['alert_id'] == str(alert.alert_id) for item in envelope['items'])
    assert sum(envelope['by_severity'].values()) == envelope['total']
    assert client.get('/alerts', params={'status_filter': 'OPEN,BOGUS'}, headers=headers).status_code == 422
    found = client.get('/alerts', params={'q': alert.alert_code}, headers=headers).json()
    assert [row['alert_id'] for row in found] == [str(alert.alert_id)]
    explanation = client.get(f'/alerts/{alert.alert_id}/explanation', headers=headers).json()
    assert [m['rule_code'] for m in explanation['matched_rules']] == ['FRD-01']


def test_only_the_case_owner_investigates_and_reports(client, db, entities, actors):
    owner, other = actors['ANALYST'], make_user(db, 'ANALYST')
    compliance, admin = actors['COMPLIANCE_OFFICER']['headers'], actors['ADMIN']['headers']
    case_id, alert = open_case(client, db, entities, owner)
    transition, evidence = f'/cases/{case_id}/transition', f'/cases/{case_id}/evidence'
    assert client.post(transition, json={'status': 'INVESTIGATING'}, headers=other['headers']).status_code == 403
    assert client.post(transition, json={'status': 'INVESTIGATING'}, headers=compliance).status_code == 403
    assert client.post(evidence, files={'file': ('a.txt', b'sao ke')}, headers=owner['headers']).status_code == 409
    assert client.post(transition, json={'status': 'INVESTIGATING'}, headers=owner['headers']).status_code == 200

    assert client.post(evidence, files={'file': ('a.txt', b'sao ke')}, headers=other['headers']).status_code == 403
    assert client.post(evidence, files={'file': ('empty.txt', b'')}, headers=owner['headers']).status_code == 422
    assert client.post('/reports', json={'case_id': case_id, 'narrative': NARRATIVE},
                       headers=other['headers']).status_code == 403
    first = client.post('/reports', json={'case_id': case_id, 'narrative': NARRATIVE}, headers=owner['headers'])
    assert first.status_code == 201
    # One open STR/SAR per case at a time.
    second = client.post('/reports', json={'case_id': case_id, 'narrative': NARRATIVE}, headers=owner['headers'])
    assert second.status_code == 409 and first.json()['report_code'] in second.json()['detail']

    conclude = {'status': 'PENDING_APPROVAL', 'conclusion': 'CONFIRMED_FRAUD'}
    assert client.post(transition, json=conclude, headers=other['headers']).status_code == 403
    assert client.post(transition, json={'status': 'PENDING_APPROVAL'}, headers=owner['headers']).status_code == 422
    assert client.post(transition, json=conclude, headers=owner['headers']).status_code == 200
    # Administrator configures the system but never decides an investigation.
    assert client.post(transition, json={'status': 'CLOSED'}, headers=admin).status_code == 403
    assert client.post(transition, json={'status': 'CLOSED'}, headers=owner['headers']).status_code == 403
    assert client.post(transition, json={'status': 'CLOSED'}, headers=compliance).status_code == 200
    closed = client.get(f'/cases/{case_id}', headers=owner['headers']).json()
    assert closed['status'] == 'CLOSED' and closed['approved_by'] == str(actors['COMPLIANCE_OFFICER']['id'])
    assert client.get(f'/alerts/{alert.alert_id}', headers=owner['headers']).json()['status'] == 'CLOSED'
    assert client.post(evidence, files={'file': ('late.txt', b'sau khi dong')}, headers=owner['headers']).status_code == 409


def test_evidence_size_limit(client, db, entities, actors, monkeypatch):
    owner = actors['ANALYST']
    case_id, _ = open_case(client, db, entities, owner)
    assert client.post(f'/cases/{case_id}/transition', json={'status': 'INVESTIGATING'},
                       headers=owner['headers']).status_code == 200
    monkeypatch.setattr(settings, 'max_evidence_bytes', 10)
    too_big = client.post(f'/cases/{case_id}/evidence', files={'file': ('big.bin', b'x' * 11)}, headers=owner['headers'])
    assert too_big.status_code == 413
    assert client.get(f'/cases/{case_id}/evidence', headers=owner['headers']).json() == []
