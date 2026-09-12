"""Demo scenarios stay deterministic whatever time of day the demo is rebuilt.

Regression: at 08:22 UTC with the default seed, a background salary landed inside the
TM-02 window of FP-BONUS-FORWARD, the pass-through ratio dropped to 0.65 and
`reset_demo_db` exited with an error.
"""
import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.rules.context import AccountWindowStats, RiskContext
from app.rules.parameters import DEFAULT_PARAMETERS
from app.rules.tm_rules import TM02PassThrough
from database.generators.history import build_dataset

WINDOW = timedelta(hours=DEFAULT_PARAMETERS['TM-02']['W_hours'])


@pytest.mark.parametrize('now', [
    datetime(2026, 9, 12, 8, 22, tzinfo=timezone.utc),
    datetime(2026, 9, 12, 3, 40, tzinfo=timezone.utc),
    datetime(2026, 9, 12, 14, 5, tzinfo=timezone.utc),
])
def test_bonus_forward_window_is_free_of_background_traffic(now):
    ds = build_dataset(seed=20260911, customers=1000, days=30, now=now)
    scenarios = [s for s in ds.scenarios if s.code == 'FP-BONUS-FORWARD']
    assert scenarios
    for scenario in scenarios:
        forward = next(t for t in scenario.transactions if t.label)
        bonus = next(t for t in scenario.transactions if not t.label)
        own = {id(t) for t in scenario.transactions}
        start = forward.occurred_at - WINDOW
        others = [t for t in ds.transactions if id(t) not in own and forward.source in (t.source, t.destination)
                  and start <= t.occurred_at <= forward.occurred_at]
        assert others == [], (now, forward.occurred_at)
        # With only the bonus in the window, TM-02 sees ~95 % forwarded and matches.
        context = RiskContext(transaction_id=uuid.uuid4(), occurred_at=forward.occurred_at,
                              amount=Decimal(forward.amount), transaction_type='TRANSFER',
                              source_account_id=uuid.uuid4(), destination_account_id=uuid.uuid4(),
                              customer_id=uuid.uuid4(), customer_risk_level='LOW', device_id=None,
                              inbound_window=AccountWindowStats(1, Decimal(bonus.amount), 1))
        assert TM02PassThrough('TM-02', 0.65, DEFAULT_PARAMETERS['TM-02']).evaluate(context).matched
