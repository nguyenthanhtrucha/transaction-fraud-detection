"""System configuration API and its effect on scoring."""
import os
from decimal import Decimal

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from app.db.models import Rule, Transaction, TransactionRuleMatch
from app.monitoring.pipeline import evaluate_transaction
from tests.support.factories import configure, tx


def put(client, headers, key, value, version, reason):
    return client.put(f'/config/{key}', json={'value': value, 'expected_version': version, 'reason': reason},
                      headers=headers)


def test_validation_optimistic_lock_and_audit(client, actors):
    admin = actors['ADMIN']['headers']
    current = client.get('/config', headers=actors['ANALYST']['headers']).json()
    value, version = current['alert_threshold'], current['versions']['alert_threshold']
    assert put(client, admin, 'alert_threshold', 0, version, 'Giá trị ngoài khoảng').status_code == 422
    assert put(client, admin, 'unknown', 1, version, 'Khoá không tồn tại').status_code == 404
    saved = put(client, admin, 'alert_threshold', value, version, 'Xác nhận lại ngưỡng hiện hành')
    assert saved.status_code == 200 and saved.json()['versions']['alert_threshold'] == version + 1
    # Regression: a stale version is a conflict (409), not a validation error.
    assert put(client, admin, 'alert_threshold', value, version, 'Phiên bản cũ').status_code == 409
    logs = client.get('/audit-logs', params={'action': 'UPDATE_CONFIG', 'target_id': 'alert_threshold'},
                      headers=admin).json()
    assert logs[0]['reason'] == 'Xác nhận lại ngưỡng hiện hành'


def test_scoring_uses_admin_weights_and_snapshots_them(client, actors, db, entities):
    admin = actors['ADMIN']['headers']
    config = client.get('/config', headers=admin).json()
    original = config['group_weights']
    try:
        changed = put(client, admin, 'group_weights', {**original, 'FRD': 0.5}, config['versions']['group_weights'],
                      'Giảm trọng số nhóm FRD')
        assert changed.status_code == 200
        (a, b, c, d), device = entities
        current = tx(db, a.account_id, b.account_id, 1_000_000)
        configure(db, 'FRD-01', N_count=1)
        weight = Decimal(str(db.get(Rule, 'FRD-01').weight))
        outcome = evaluate_transaction(db, current.transaction_id, Decimal('99'))
        assert outcome['status'] == 'APPROVED'
        assert Decimal(str(outcome['risk_score'])) == (weight * Decimal('0.5') * 100).quantize(Decimal('0.01'))
        stored = db.get(Transaction, current.transaction_id)
        assert stored.scoring_config['group_weights']['FRD'] == 0.5
        assert stored.scoring_config['alert_threshold'] == 99.0
        match = db.query(TransactionRuleMatch).filter_by(transaction_id=current.transaction_id, rule_code='FRD-01').one()
        assert match.matched_signals['scoring'] == {'rule_weight': float(weight), 'group': 'FRD', 'group_weight': 0.5}
    finally:
        latest = client.get('/config', headers=admin).json()
        put(client, admin, 'group_weights', original, latest['versions']['group_weights'], 'Khôi phục trọng số')
