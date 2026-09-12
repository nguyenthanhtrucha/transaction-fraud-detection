"""Watchlist entries reach the rule engine through the context builder."""
import os
from datetime import timedelta

import pytest

pytestmark = pytest.mark.skipif(os.environ.get('TMFD_INTEGRATION') != '1', reason='Dedicated PostgreSQL test DB required')

from app.db.models import Watchlist
from app.monitoring.context_builder import build_context
from app.rules.engine import evaluate_all_rules
from tests.support.factories import NOW, tx


def test_watchlisted_device_feeds_tm06(db, entities):
    (a, b, c, d), device = entities
    current = tx(db, a.account_id, b.account_id, 2_000_000, device_id=device.device_id,
                 ip_address='198.51.100.77', ip_country_code='VN')
    assert not build_context(db, current).is_watchlisted_device
    db.add(Watchlist(entity_type='DEVICE', entity_value=device.device_fingerprint, source='LAW_ENFORCEMENT',
                     reason='Thiết bị thu giữ trong vụ lừa đảo', effective_from=NOW - timedelta(days=1)))
    db.flush()
    context = build_context(db, current)
    assert context.is_watchlisted_device
    result = {r.rule_code: r for r in evaluate_all_rules(db, context)}['TM-06']
    assert result.matched and result.watchlist_hit
    assert result.matched_signals['watchlisted_device'] is True
